# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0

"""Canonical seed data for a deterministic, role-complete local environment.

Single source of truth for the synthetic, role-labeled accounts layered on top
of the legacy ``init_db`` lists. Consumed by ``init_db()`` (models are passed
in to avoid a circular import with ``se_models``) and, later, by the shared
test fixtures and the top-level ``e2e`` suite so every surface logs in as the
same, documented accounts — see ``docs/ROLE_FEATURE_MATRIX.md``. Ships no real
personal data.
"""

import datetime

DEV_PASSWORD = "1"  # noqa: S105 — dev-only local accounts; never used in prod

ROLE_ACCOUNTS = [
    {
        "email": "admin@se.dev",
        "role": 5,
        "last_name": "Админ",
        "first_name": "Локальный",
        "staff": True,
    },
    {
        "email": "review@se.dev",
        "role": 3,
        "last_name": "Ревьюер",
        "first_name": "Локальный",
        "staff": False,
    },
    {
        "email": "thesis@se.dev",
        "role": 2,
        "last_name": "Автор",
        "first_name": "Локальный",
        "staff": False,
    },
    {
        "email": "user@se.dev",
        "role": 0,
        "last_name": "Пользователь",
        "first_name": "Локальный",
        "staff": False,
    },
]

STAFF_ACCOUNTS = [
    {
        "email": "staff@se.dev",
        "role": 3,
        "last_name": "Сотрудник",
        "first_name": "Локальный",
        "staff": True,
    },
]


def apply_seed(db, users_model, staff_model, generate_password_hash, models=None) -> None:  # noqa: C901
    """Insert the deterministic role accounts into the freshly initialised DB.

    Idempotent per email (an existing account is never duplicated). Called from
    ``init_db`` after the legacy lists, so ``user.role`` and the ``Staff`` row
    gate every surface with no post-seed mutation needed.
    """
    for account in ROLE_ACCOUNTS + STAFF_ACCOUNTS:
        if users_model.query.filter_by(email=account["email"]).first() is not None:
            continue
        user = users_model(
            email=account["email"],
            password_hash=generate_password_hash(DEV_PASSWORD, method="pbkdf2:sha256"),
            first_name=account["first_name"],
            last_name=account["last_name"],
            role=account["role"],
        )
        db.session.add(user)
        db.session.commit()
        if account.get("staff"):
            db.session.add(
                staff_model(
                    user_id=user.id,
                    official_email=account["email"],
                    position="Тестовый сотрудник",
                    still_working=True,
                )
            )
            db.session.commit()

    # --- Lookup tables (only if models dict provided) ---
    if models is None:
        return

    areas_of_study_model = models.get("areas_of_study")
    worktype_model = models.get("worktype")
    themes_level_model = models.get("themes_level")
    courses_model = models.get("courses")
    post_type_model = models.get("post_type")
    company_model = models.get("company")
    posts_model = models.get("posts")
    summer_school_model = models.get("summer_school")
    thesis_model = models.get("thesis")
    current_thesis_model = models.get("current_thesis")
    diploma_themes_model = models.get("diploma_themes")

    # 1. AreasOfStudy
    for area_name in [
        "Программная инженерия",
        "Информационные системы",
        "Математическое обеспечение",
    ]:
        if not areas_of_study_model.query.filter_by(area=area_name).first():
            db.session.add(areas_of_study_model(area=area_name))
    db.session.commit()

    # 2. Worktype
    worktype_names = ["Курсовая работа", "Дипломная работа", "Производственная практика"]
    worktype_objs = {}
    for name in worktype_names:
        obj = worktype_model.query.filter_by(type=name).first()
        if not obj:
            obj = worktype_model(type=name)
            db.session.add(obj)
            db.session.commit()
        worktype_objs[name] = obj

    # 3. ThemesLevel
    level_names = ["Бакалавр", "Магистр", "Специалист"]
    level_objs = {}
    for name in level_names:
        obj = themes_level_model.query.filter_by(level=name).first()
        if not obj:
            obj = themes_level_model(level=name)
            db.session.add(obj)
            db.session.commit()
        level_objs[name] = obj

    # 4. Courses
    course_data = [
        {"name": "Программная инженерия", "code": "09.03.04"},
        {"name": "Информационные системы", "code": "09.03.02"},
        {"name": "Фундаментальная информатика", "code": "02.03.02"},
    ]
    course_objs = {}
    for cd in course_data:
        obj = courses_model.query.filter_by(code=cd["code"]).first()
        if not obj:
            obj = courses_model(name=cd["name"], code=cd["code"])
            db.session.add(obj)
            db.session.commit()
        course_objs[cd["code"]] = obj

    # 5. PostType
    post_type_names = ["Новость", "Объявление"]
    post_type_objs = {}
    for i, name in enumerate(post_type_names, 1):
        obj = post_type_model.query.filter_by(name=name).first()
        if not obj:
            obj = post_type_model(type=i, name=name)
            db.session.add(obj)
            db.session.commit()
        post_type_objs[name] = obj

    # 7. Staff — 2 more
    staff_extra = [
        {
            "email": "staff2@se.dev",
            "last_name": "Петров",
            "first_name": "Пётр",
            "role": 3,
            "staff": True,
            "position": "Доцент",
            "science_degree": "Кандидат наук",
        },
        {
            "email": "staff3@se.dev",
            "last_name": "Сидоров",
            "first_name": "Сидр",
            "role": 3,
            "staff": True,
            "position": "Старший преподаватель",
            "science_degree": None,
        },
    ]
    for account in staff_extra:
        if users_model.query.filter_by(email=account["email"]).first() is not None:
            continue
        user = users_model(
            email=account["email"],
            password_hash=generate_password_hash(DEV_PASSWORD, method="pbkdf2:sha256"),
            first_name=account["first_name"],
            last_name=account["last_name"],
            role=account["role"],
        )
        db.session.add(user)
        db.session.commit()
        db.session.add(
            staff_model(
                user_id=user.id,
                official_email=account["email"],
                position=account["position"],
                science_degree=account.get("science_degree"),
                still_working=True,
            )
        )
        db.session.commit()

    # Get references to seeded users
    admin_user = users_model.query.filter_by(email="admin@se.dev").first()
    thesis_user = users_model.query.filter_by(email="thesis@se.dev").first()
    staff2_user = users_model.query.filter_by(email="staff2@se.dev").first()

    # Get Staff rows for thesis FK
    staff1 = staff_model.query.filter_by(official_email="staff@se.dev").first()
    staff2 = staff_model.query.filter_by(official_email="staff2@se.dev").first()
    staff3 = staff_model.query.filter_by(official_email="staff3@se.dev").first()

    # 8. Company
    company_names = ["Яндекс", "СберТех", "Лаборатория Касперского"]
    company_objs = {}
    for name in company_names:
        obj = company_model.query.filter_by(name=name).first()
        if not obj:
            obj = company_model(name=name, status=1)
            db.session.add(obj)
            db.session.commit()
        company_objs[name] = obj

    # 9. Posts
    posts_data = [
        {
            "title": "Начало приёма заявок на практику",
            "text": "Открыт приём заявок на летнюю практику 2026 года. Студенты могут подать заявки до 1 марта.",
            "type": "Новость",
        },
        {
            "title": "Результаты защиты дипломов",
            "text": "Состоялись защиты дипломных работ. Все студенты успешно защитились.",
            "type": "Новость",
        },
        {
            "title": "Обновление расписания",
            "text": "Опубликовано обновлённое расписание занятий на весенний семестр.",
            "type": "Объявление",
        },
    ]
    for pd in posts_data:
        if not posts_model.query.filter_by(title=pd["title"]).first():
            db.session.add(
                posts_model(
                    title=pd["title"],
                    text=pd["text"],
                    author_id=admin_user.id,
                    type_id=post_type_objs[pd["type"]].id,
                    created_on=datetime.datetime.now(datetime.UTC),
                )
            )
    db.session.commit()

    # 10. SummerSchool
    summer_data = [
        {
            "year": 2024,
            "project_name": "Система анализа текстов",
            "description": "Разработка системы анализа текстов на естественном языке",
            "tech": "Python, NLP",
            "repo": "",
            "advisors": "Петров П.",
            "requirements": "Знание Python",
        },
        {
            "year": 2024,
            "project_name": "Веб-платформа для курсов",
            "description": "Платформа для проведения онлайн-курсов с автоматической проверкой",
            "tech": "Flask, React",
            "repo": "",
            "advisors": "Сидоров С.",
            "requirements": "Знание JS",
        },
        {
            "year": 2025,
            "project_name": "Мобильное приложение для кампуса",
            "description": "Мобильное приложение для навигации по кампусу и расписания",
            "tech": "Kotlin, Compose",
            "repo": "",
            "advisors": "Петров П.",
            "requirements": "Знание Android",
        },
    ]
    for sd in summer_data:
        if not summer_school_model.query.filter_by(project_name=sd["project_name"]).first():
            db.session.add(summer_school_model(**sd))
    db.session.commit()

    # 11. Thesis
    thesis_data = [
        {
            "name_ru": "Разработка веб-приложения для управления проектами",
            "name_en": "Web application for project management",
            "author": "Тестов Автор",
            "author_id": thesis_user.id,
            "supervisor_id": staff1.id,
            "publish_year": 2025,
            "type_id": worktype_objs["Курсовая работа"].id,
            "course_id": course_objs["09.03.04"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Программная инженерия")
            .first()
            .id,
        },
        {
            "name_ru": "Анализ данных в информационных системах",
            "name_en": "Data analysis in information systems",
            "author": "Тестов Автор",
            "author_id": thesis_user.id,
            "supervisor_id": staff2.id,
            "publish_year": 2025,
            "type_id": worktype_objs["Дипломная работа"].id,
            "course_id": course_objs["09.03.02"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Информационные системы")
            .first()
            .id,
        },
        {
            "name_ru": "Математическое моделирование процессов",
            "name_en": "Mathematical modeling of processes",
            "author": "Тестов Автор",
            "author_id": thesis_user.id,
            "supervisor_id": staff3.id,
            "publish_year": 2024,
            "type_id": worktype_objs["Курсовая работа"].id,
            "course_id": course_objs["02.03.02"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Математическое обеспечение")
            .first()
            .id,
        },
    ]
    for td in thesis_data:
        if not thesis_model.query.filter_by(name_ru=td["name_ru"]).first():
            db.session.add(thesis_model(**td))
    db.session.commit()

    # 12. CurrentThesis
    current_data = [
        {
            "title": "Разработка системы тестирования",
            "author_id": thesis_user.id,
            "supervisor_id": staff1.id,
            "worktype_id": worktype_objs["Курсовая работа"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Программная инженерия")
            .first()
            .id,
        },
        {
            "title": "Интеграция платежных систем",
            "author_id": admin_user.id,
            "supervisor_id": staff2.id,
            "worktype_id": worktype_objs["Дипломная работа"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Информационные системы")
            .first()
            .id,
        },
        {
            "title": "Оптимизация алгоритмов маршрутизации",
            "author_id": staff2_user.id,
            "supervisor_id": staff3.id,
            "worktype_id": worktype_objs["Производственная практика"].id,
            "area_id": areas_of_study_model.query.filter_by(area="Математическое обеспечение")
            .first()
            .id,
        },
    ]
    for cd in current_data:
        if not current_thesis_model.query.filter_by(title=cd["title"]).first():
            db.session.add(current_thesis_model(**cd))
    db.session.commit()

    # 13. DiplomaThemes
    diploma_data = [
        {
            "title": "Система автоматизации тестирования ПО",
            "status": 2,
            "description": "Разработка системы для автоматического тестирования",
            "author_id": thesis_user.id,
            "consultant_id": admin_user.id,
            "company_id": company_objs["Яндекс"].id,
        },
        {
            "title": "Платформа для онлайн-обучения",
            "status": 0,
            "description": "Платформа с поддержкой видео-лекций и тестов",
            "author_id": thesis_user.id,
            "consultant_id": admin_user.id,
            "company_id": company_objs["СберТех"].id,
        },
        {
            "title": "Система анализа сетевого трафика",
            "status": 2,
            "description": "Система для мониторинга и анализа сетевого трафика",
            "author_id": thesis_user.id,
            "consultant_id": admin_user.id,
            "company_id": company_objs["Лаборатория Касперского"].id,
        },
    ]
    for dd in diploma_data:
        if not diploma_themes_model.query.filter_by(title=dd["title"]).first():
            theme = diploma_themes_model(**dd)
            db.session.add(theme)
            db.session.commit()
            # Add levels (M2M)
            bachelor = themes_level_model.query.filter_by(level="Бакалавр").first()
            master = themes_level_model.query.filter_by(level="Магистр").first()
            if bachelor:
                theme.levels.append(bachelor)
            if master:
                theme.levels.append(master)
            db.session.commit()
