# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0

import csv
import io
from contextlib import suppress
from urllib.parse import urlencode

from flask import Response, abort, flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from sqlalchemy import inspect, or_
from wtforms import (
    BooleanField,
    HiddenField,
    IntegerField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import InputRequired

from se_constants import area_display_name
from se_models import db


class CrudView:
    model = None
    endpoint = ""
    name = ""
    can_delete = True
    can_create = True
    can_edit = True
    can_export = True
    column_list = None
    column_labels = None
    column_choices = None
    column_formatters = None
    form_columns = None
    form_overrides = None
    form_args = None
    form_widget_args = None
    form_extra_fields = None
    column_display_pk = False
    link_column = None
    search_fields = ()
    list_filter_columns = ()
    list_filter_choices = None
    form_exclude_columns = ()
    form_multi_select_relationships = ()
    archive_enabled = False
    bulk_archive_enabled = False
    archive_status_field = "status"
    archived_value = 3

    def __init__(self, app, model, endpoint, name=None):
        self.model = model
        self.endpoint = endpoint
        self.name = name or (model.__name__ if model else endpoint)
        if model:
            self._register_routes(app)

    def _register_routes(self, app):
        app.add_url_rule(
            f"/admin/{self.endpoint}/",
            endpoint=f"{self.endpoint}.index_view",
            view_func=self.index_view,
            methods=["GET"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/new/",
            endpoint=f"{self.endpoint}.create_view",
            view_func=self.create_view,
            methods=["GET", "POST"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/edit/",
            endpoint=f"{self.endpoint}.edit_view",
            view_func=self.edit_view,
            methods=["GET", "POST"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/delete/",
            endpoint=f"{self.endpoint}.delete_view",
            view_func=self.delete_view,
            methods=["POST"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/details/",
            endpoint=f"{self.endpoint}.details_view",
            view_func=self.details_view,
            methods=["GET"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/action/",
            endpoint=f"{self.endpoint}.action_view",
            view_func=self.action_view,
            methods=["POST"],
        )
        app.add_url_rule(
            f"/admin/{self.endpoint}/export/<export_type>/",
            endpoint=f"{self.endpoint}.export",
            view_func=self.export_view,
            methods=["GET"],
        )

    def _get_columns(self):
        mapper = inspect(self.model)
        all_cols = [c.key for c in mapper.columns]
        rel_cols = [r.key for r in mapper.relationships]
        if self.column_list:
            return self.column_list
        return all_cols + rel_cols

    def _get_form_columns(self):
        mapper = inspect(self.model)
        all_cols = [c.key for c in mapper.columns if c.key != mapper.primary_key[0].key]
        if self.form_columns:
            return list(self.form_columns)
        return [c for c in all_cols if c not in (self.form_exclude_columns or ())]

    def _get_pk(self):
        return inspect(self.model).primary_key[0].key

    def _get_obj(self, id):
        pk = self._get_pk()
        return self.model.query.filter_by(**{pk: id}).first()

    def _list_query(self):
        return self.model.query

    def _count_query(self):
        return self._list_query()

    def _fk_relationship(self, mapper, col):
        return next((r for r in mapper.relationships if col in r.local_columns), None)

    def _fk_choices(self, col_key, relationship, obj):
        """Build ``(id, label)`` choices for a to-one relationship field.

        The population is the target's ``form_fk_query`` override (or every row
        by default). A value on the edited object that falls outside a filtered
        population is still shown, with its real label, so an existing row is
        never silently rewritten to ``#<id>``.
        """
        target = relationship.mapper.class_
        query = self.form_fk_query(col_key, relationship)
        rows = (query if query is not None else target.query).all()
        labels = [(row.id, self._fk_row_label(row)) for row in rows]
        labels.sort(key=lambda pair: pair[1].lower())

        # Disambiguate duplicate labels (e.g. identical full names in Users) so
        # every option stays distinguishable; append the account/email qualifier.
        seen = {}
        for _, text in labels:
            seen[text] = seen.get(text, 0) + 1
        if any(count > 1 for count in seen.values()):
            qualifiers = {row.id: self._fk_row_qualifier(row) for row in rows}
            labels = [
                (value, f"{text} ({qualifiers[value]})" if seen[text] > 1 else text)
                for value, text in labels
            ]

        current = getattr(obj, col_key, None) if obj is not None else None
        ids = {pair[0] for pair in labels}
        if current is not None and current not in ids:
            current_row = db.session.get(target, current)
            label = (
                self._fk_row_label(current_row)
                if current_row is not None
                else f"#{current} (не найден)"
            )
            labels.insert(0, (current, label))
        return labels

    def _fk_row_label(self, row):
        """Human label for an FK target row.

        Name-bearing rows (Users, Staff linked to a Users account) render as
        "Фамилия И.О."; lookup tables fall back to their single display column
        (area/type/name/level/…). ``#<id>`` only for rows with no label source.
        """
        area_val = getattr(row, "area", None)
        if area_val:
            return area_display_name(getattr(row, "id", None), str(area_val))
        name = self._fk_row_name(row)
        if name:
            return name
        for attr in (
            "area",
            "type",
            "name",
            "title",
            "level",
            "code",
            "official_email",
            "email",
            "login",
        ):
            value = getattr(row, attr, None)
            if value:
                return str(value)
        return f"#{getattr(row, 'id', '?')}"

    def _fk_row_name(self, row):
        source = row if getattr(row, "last_name", None) else getattr(row, "user", None)
        if source is None:
            return None
        last = getattr(source, "last_name", None)
        if not last:
            return None
        parts = [last]
        parts.extend(
            value[0] + "."
            for value in (getattr(source, "first_name", None), getattr(source, "middle_name", None))
            if value
        )
        return " ".join(parts)

    def _fk_row_qualifier(self, row):
        """Short account qualifier used when two FK options share a label."""
        user = getattr(row, "user", None)
        for attr in ("official_email", "email", "login", "code"):
            value = getattr(user if user is not None else row, attr, None)
            if value:
                return str(value)
        return f"id {getattr(row, 'id', '?')}"

    def _filter_choices(self, col_key):
        choices = None
        if self.list_filter_choices and col_key in self.list_filter_choices:
            choices = self.list_filter_choices[col_key]
        elif self.column_choices and col_key in self.column_choices:
            choices = self.column_choices[col_key]
        if choices:
            return [(str(value), label) for value, label in choices]
        return [(str(value), str(value)) for value in self._distinct_values(col_key)]

    def _distinct_values(self, col_key):
        query = self._list_query()
        try:
            return sorted(
                {row[0] for row in query.with_entities(getattr(self.model, col_key)).all()}
            )
        except Exception:
            return []

    def index_view(self):
        page = request.args.get("page", 1, type=int)
        page_size = min(request.args.get("page_size", 20, type=int) or 20, 200)
        sort = request.args.get("sort", self._get_pk(), type=str)
        desc = request.args.get("desc", 0, type=int)
        search = (request.args.get("search") or "").strip()

        query = self._list_query()
        if search and self.search_fields:
            like = f"%{search}%"
            query = query.filter(
                or_(*[getattr(self.model, field).ilike(like) for field in self.search_fields])
            )

        active_filters = {}
        for col_key in self.list_filter_columns or ():
            raw = request.args.get(col_key)
            if raw not in (None, ""):
                active_filters[col_key] = raw
                try:
                    value = int(raw)
                except ValueError:
                    value = raw
                query = query.filter(getattr(self.model, col_key) == value)

        sort_col = getattr(self.model, sort, None)
        order = None
        if sort_col is not None:
            with suppress(Exception):
                order = sort_col.desc() if desc else sort_col.asc()
        if order is not None:
            query = query.order_by(order)
        total = query.count()
        items = query.offset((page - 1) * page_size).limit(page_size).all()
        columns = self._get_columns()
        labels = self.column_labels or {}
        choices = self.column_choices or {}
        pk = self._get_pk()

        filter_params = {}
        if search:
            filter_params["search"] = search
        filter_params.update(active_filters)
        filter_qs = urlencode(filter_params)

        filters = [
            {
                "key": col_key,
                "label": labels.get(col_key, col_key),
                "choices": self._filter_choices(col_key),
                "current": active_filters.get(col_key, ""),
            }
            for col_key in (self.list_filter_columns or ())
        ]

        return render_template(
            "admin/list.html",
            items=items,
            columns=columns,
            labels=labels,
            choices=choices,
            column_formatters=self.column_formatters or {},
            column_display_pk=self.column_display_pk,
            link_column=self.link_column,
            pk=pk,
            endpoint=self.endpoint,
            name=self.name,
            page=page,
            page_size=page_size,
            total=total,
            can_create=self.can_create,
            can_delete=self.can_delete,
            can_edit=self.can_edit,
            can_export=self.can_export,
            sort=sort,
            desc=desc,
            search=search,
            searchable=bool(self.search_fields),
            filters=filters,
            filter_qs=filter_qs,
            archive_enabled=self.archive_enabled,
            bulk_archive_enabled=self.bulk_archive_enabled,
            archive_status_field=self.archive_status_field,
            archived_value=self.archived_value,
        )

    def create_view(self):
        if not self.can_create:
            abort(404)
        form = self._build_form()
        if form.validate_on_submit():
            reason = self.form_change_error(None, form)
            obj = self.model() if self.model is not None else None
            if obj is None:
                abort(500)
            if reason:
                flash(reason, "danger")
            else:
                self._populate_obj(obj, form)
                db.session.add(obj)
                db.session.commit()
                return redirect(url_for(f"{self.endpoint}.index_view"))
        return render_template(
            "admin/form.html", form=form, endpoint=self.endpoint, name=self.name, is_edit=False
        )

    def edit_view(self):
        if not self.can_edit:
            abort(404)
        self._get_pk()
        obj_id = request.args.get("id", type=int)
        obj = self._get_obj(obj_id)
        if not obj:
            abort(404)
        self.on_form_prefill(obj, obj_id)
        form = self._build_form(obj)
        if form.validate_on_submit():
            reason = self.form_change_error(obj, form)
            if reason:
                flash(reason, "danger")
            else:
                self._populate_obj(obj, form)
                self.on_model_change(form, obj, False)
                db.session.commit()
                return redirect(url_for(f"{self.endpoint}.index_view"))
        return render_template(
            "admin/form.html", form=form, endpoint=self.endpoint, name=self.name, is_edit=True
        )

    def delete_view(self):
        if not self.can_delete:
            abort(404)
        self._get_pk()
        obj_id = request.form.get("id", type=int)
        obj = self._get_obj(obj_id)
        if obj:
            db.session.delete(obj)
            db.session.commit()
        return redirect(url_for(f"{self.endpoint}.index_view"))

    def details_view(self):
        self._get_pk()
        obj_id = request.args.get("id", type=int)
        obj = self._get_obj(obj_id)
        if not obj:
            abort(404)
        columns = self._get_columns()
        labels = self.column_labels or {}
        pk = self._get_pk()
        return render_template(
            "admin/details.html",
            obj=obj,
            columns=columns,
            labels=labels,
            pk=pk,
            endpoint=self.endpoint,
            name=self.name,
            can_edit=self.can_edit,
            can_delete=self.can_delete,
        )

    def action_view(self):
        ids = request.form.getlist("id", type=int)
        action = request.form.get("action", "delete")
        if action == "delete":
            for obj_id in ids:
                obj = self._get_obj(obj_id)
                if obj:
                    db.session.delete(obj)
            db.session.commit()
        return redirect(url_for(f"{self.endpoint}.index_view"))

    def export_view(self, export_type):
        if export_type != "csv":
            abort(404)

        out = io.StringIO()
        writer = csv.writer(out)
        cols = self._get_columns()
        labels = self.column_labels or {}
        writer.writerow([labels.get(c, c) for c in cols])
        for obj in self._list_query().all():
            row = []
            for c in cols:
                value = getattr(obj, c, "")
                # CSV formula injection guard: prefix cells starting with
                # spreadsheet-control characters so formulas don't execute.
                if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
                    value = "'" + value
                row.append(value)
            writer.writerow(row)

        return Response(
            out.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename={self.endpoint}.csv"},
        )

    def _build_form(self, obj=None):
        class _AdminForm(FlaskForm):
            pass

        pk = self._get_pk()
        if obj:
            setattr(_AdminForm, pk, HiddenField(default=getattr(obj, pk)))

        mapper = inspect(self.model)
        form_cols = self._get_form_columns()

        if self.form_extra_fields:
            for name in self.form_extra_fields:
                if name not in form_cols:
                    form_cols.append(name)
        for name in self.form_multi_select_relationships or ():
            if name not in form_cols:
                form_cols.append(name)

        for col_key in form_cols:
            spec = self._field_spec(mapper, col_key, obj)
            if spec is None:
                continue
            field_cls, kwargs = spec
            setattr(_AdminForm, col_key, field_cls(**kwargs))

        _AdminForm.submit = SubmitField("Save")
        return _AdminForm(request.form if request.method == "POST" else None)

    def _multi_relationship_spec(self, mapper, col_key, obj):
        """Build a ``SelectMultipleField`` spec for a many-to-many form field."""
        if col_key not in (self.form_multi_select_relationships or ()):
            return None
        if col_key in mapper.columns:
            return None
        multi_rel = mapper.relationships.get(col_key)
        if multi_rel is None:
            return None
        target = multi_rel.mapper.class_
        choices = [(str(row.id), self._fk_row_label(row)) for row in target.query.all()]
        choices.sort(key=lambda pair: pair[1].lower())
        current_ids = [row.id for row in (getattr(obj, col_key, []) or [])] if obj else []
        return SelectMultipleField, {
            "label": (self.column_labels or {}).get(col_key, col_key),
            "default": current_ids,
            "coerce": int,
            "choices": choices,
        }

    def _field_spec(self, mapper, col_key, obj):
        """Return ``(field_cls, kwargs)`` for a form column, or ``None`` to skip."""
        multi = self._multi_relationship_spec(mapper, col_key, obj)
        if multi is not None:
            return multi

        col = mapper.columns.get(col_key)
        default = getattr(obj, col_key, None) if obj else None

        relationship = None
        if col is not None and col.foreign_keys and col_key != self._get_pk():
            relationship = self._fk_relationship(mapper, col)
        label = (self.column_labels or {}).get(
            col_key,
            getattr(relationship, "key", col_key) if relationship else col_key,
        )

        if self.form_overrides and col_key in self.form_overrides:
            field_cls = self.form_overrides[col_key]
        elif relationship is not None:
            field_cls = SelectField
        elif col is None:
            return None
        elif isinstance(col.type, db.Text if hasattr(db, "Text") else type(None)):
            field_cls = TextAreaField
        elif isinstance(col.type, db.Integer if hasattr(db, "Integer") else type(None)):
            field_cls = IntegerField
        elif isinstance(col.type, db.Boolean if hasattr(db, "Boolean") else type(None)):
            field_cls = BooleanField
        elif isinstance(col.type, db.String if hasattr(db, "String") else type(None)):
            field_cls = StringField
        else:
            field_cls = StringField

        kwargs = {"label": label, "default": default}

        if relationship is not None:
            choices = self._fk_choices(col_key, relationship, obj)
            if not col.nullable:
                choices = [(str(value), text) for value, text in choices]
                kwargs["validators"] = [InputRequired()]
            else:
                choices = [("", "—"), *[(str(value), text) for value, text in choices]]
            if default is None:
                kwargs["default"] = ""
            kwargs["coerce"] = lambda value: int(value) if value not in (None, "") else None
            kwargs["choices"] = choices

        if self.form_args and col_key in self.form_args:
            kwargs.update(self.form_args[col_key])

        if self.form_widget_args and col_key in self.form_widget_args:
            kwargs["render_kw"] = self.form_widget_args[col_key]

        self._apply_extra_form_choices(kwargs, field_cls, col_key, obj)

        return field_cls, kwargs

    def _apply_extra_form_choices(self, kwargs, field_cls, col_key, obj):
        if obj is None or field_cls is not SelectField:
            return
        extra = self.extend_form_choices(col_key, obj)
        if extra:
            kwargs["choices"] = [*(kwargs.get("choices") or []), *extra]

    def _populate_obj(self, obj, form):
        mapper = inspect(self.model)
        for col_key in self._get_form_columns():
            if hasattr(form, col_key):
                val = getattr(form, col_key).data
                col = mapper.columns.get(col_key)
                if col is not None:
                    setattr(obj, col_key, val)
        for col_key in self.form_multi_select_relationships or ():
            if not hasattr(form, col_key):
                continue
            ids = getattr(form, col_key).data or []
            rel = mapper.relationships.get(col_key)
            if rel is None:
                continue
            target = rel.mapper.class_
            if ids:
                setattr(obj, col_key, list(target.query.filter(target.id.in_(ids)).all()))
            else:
                setattr(obj, col_key, [])

    def on_form_prefill(self, obj, obj_id):
        pass

    def on_model_change(self, form, model, is_created):
        pass

    def extend_form_choices(self, col_key, obj):
        """Return extra ``(value, label)`` pairs to append to a SelectField.

        Called per form column during build when an object is being edited;
        lets a view add context-dependent options (e.g. preserve an internal
        state value during edit without offering it for new rows).
        """
        if col_key is None or obj is None:  # pragma: no cover - both always set
            return
        return

    def form_fk_query(self, col_key, relationship):
        """Return a filtered query for a to-one FK field's target, or ``None``.

        Override in a view to restrict a dropdown's population (e.g. only
        active staff may be supervisors). A value already stored on the edited
        row is preserved by ``_fk_choices`` even when it falls outside the
        filter, so restricting a dropdown never rewrites existing data.
        """
        if col_key is None or relationship is None:  # pragma: no cover - both always set
            return
        return

    def form_change_error(self, obj, form):
        """Return an error message to block an edit, or ``None`` to allow it.

        Runs after validation, before the form is applied to the object.
        """
        if obj is None or form is None:  # pragma: no cover - both always set
            return
        return
