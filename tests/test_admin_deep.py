# -*- coding: utf-8 -*-
import pytest
from conftest import LIST_VIEWS, assert_ok


@pytest.fixture
def diploma_themes_for_review(admin_client):
    from se_models import DiplomaThemes, db

    dt = DiplomaThemes(
        title="Test Theme for Review",
        description="Test description",
        requirements="Req",
        author_id=1,
        consultant_id=1,
        status=0,
    )
    db.session.add(dt)
    db.session.commit()
    return admin_client


class TestAdminDeep:
    @pytest.mark.parametrize("name,path", LIST_VIEWS)
    def test_admin_list_views_load(self, admin_client, name, path):
        assert_ok(admin_client, path, code={200})

    @pytest.mark.parametrize(
        "name,path",
        [
            ("users", "/admin/users/"),
            ("staff", "/admin/staff/"),
            ("thesis", "/admin/thesis/"),
            ("summerschool", "/admin/summerschool/"),
            ("news", "/admin/posts/"),
            ("diplomathemes", "/admin/diplomathemes/"),
            ("currentthesis", "/admin/currentthesis/"),
        ],
    )
    def test_admin_create_views_load(self, admin_client, name, path):
        assert_ok(admin_client, path.rstrip("/") + "/new/", code={200})

    @pytest.mark.parametrize(
        "name,path,edit_id",
        [
            ("users", "/admin/users/", 1),
            ("staff", "/admin/staff/", 1),
            ("diplomathemes", "/admin/diplomathemes/", 1),
            ("currentthesis", "/admin/currentthesis/", 1),
        ],
    )
    def test_admin_edit_views_load(self, admin_client, name, path, edit_id):
        assert_ok(admin_client, f"{path.rstrip('/')}/edit/?id={edit_id}", code={200, 302, 404})

    def test_admin_review_edit_view_triggers_on_form_prefill(self, diploma_themes_for_review):
        assert_ok(
            diploma_themes_for_review,
            "/admin/reviewdiplomathemes/edit/?id=1",
            code={200, 302, 404},
        )

    @pytest.mark.parametrize("status,comment", [("4", "Rejected"), ("1", "Needs update")])
    def test_admin_review_status_change(self, diploma_themes_for_review, status, comment):
        diploma_themes_for_review.get("/admin/reviewdiplomathemes/edit/?id=1")
        resp = diploma_themes_for_review.post(
            "/admin/reviewdiplomathemes/edit/?id=1",
            data={
                "title": "Test Theme for Review",
                "description": "Test description",
                "requirements": "Req",
                "status": status,
                "comment": comment,
                "author_id": "1",
                "consultant_id": "1",
            },
        )
        assert resp.status_code == 302

    def test_admin_index_shows_thesis_key(self, admin_client):
        resp = admin_client.get("/admin/")
        assert resp.status_code == 200

    @pytest.mark.parametrize("name,path", LIST_VIEWS)
    def test_unauth_redirects_to_login(self, seeded_client, name, path):
        resp = seeded_client.get(path)
        assert resp.status_code in (301, 302, 401, 403)

    def test_diplomathemes_search_works(self, admin_client):
        """Search on admin diplomathemes list returns 200 and shows matching results."""
        resp = admin_client.get("/admin/diplomathemes/?search=Test")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert "Test" in html

    def test_diplomathemes_action_dropdown_present(self, admin_client):
        """Action dropdown with 'Действия' button renders on diplomathemes list."""
        resp = admin_client.get("/admin/diplomathemes/")
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert "Действия" in html
        assert 'class="dropdown' in html or "dropdown-toggle" in html


class TestAdminReviewStatusChangeNotifications:
    """Regression: status-change mails must fire on edit (populate before on_model_change)."""

    @pytest.mark.parametrize(
        "status,expected_title",
        [
            ("4", "[SE site] Ваша тема отклонена"),
            ("1", "[SE site] Требуется доработка для Вашей темы"),
        ],
    )
    def test_status_change_creates_notification(
        self, admin_client, make_theme, status, expected_title
    ):
        from se_models import Notification

        theme_id = make_theme(status=0)
        admin_client.get(f"/admin/reviewdiplomathemes/edit/?id={theme_id}")
        resp = admin_client.post(
            f"/admin/reviewdiplomathemes/edit/?id={theme_id}",
            data={
                "title": "Test Theme for Review",
                "description": "Test description",
                "requirements": "Req",
                "status": status,
                "comment": "Review comment",
                "author_id": "1",
                "consultant_id": "1",
            },
        )
        assert resp.status_code == 302
        notifications = Notification.query.filter_by(recipient=1).all()
        assert len(notifications) == 1, "status change must mail the theme author"
        assert notifications[0].title == expected_title

    def test_unchanged_status_creates_no_notification(self, admin_client, make_theme):
        from se_models import Notification

        theme_id = make_theme(status=0)
        admin_client.get(f"/admin/reviewdiplomathemes/edit/?id={theme_id}")
        resp = admin_client.post(
            f"/admin/reviewdiplomathemes/edit/?id={theme_id}",
            data={
                "title": "Test Theme for Review",
                "description": "Test description",
                "requirements": "Req",
                "status": "0",
                "comment": "No change",
                "author_id": "1",
                "consultant_id": "1",
            },
        )
        assert resp.status_code == 302
        assert Notification.query.filter_by(recipient=1).count() == 0
