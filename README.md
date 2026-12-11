# Конструирование программного обеспечения

Репозиторий курсового проекта «Разработка web-приложения генерации учебного расписания».

В `reports/` находятся лабораторные работы. В `scheduler_lab/` находится учебное ядро генератора расписания. В ветке `lab8` добавлено приложение: Django REST API в `server/`, интерфейс React в `frontend/` и PostgreSQL.

## Запуск лабораторной №8

Из корня репозитория в PowerShell:

```powershell
py -m pip install -r server/requirements.txt
$env:POSTGRES_PASSWORD = '<пароль PostgreSQL>'
$env:PGPASSWORD = $env:POSTGRES_PASSWORD
createdb -h 127.0.0.1 -U postgres scheduler
py server/manage.py migrate
$env:SCHEDULER_EDITOR_PASSWORD = '<отдельный пароль для входа в приложение>'
py server/manage.py seed_demo
py server/manage.py runserver 127.0.0.1:8002
```

Если база `scheduler` уже существует, строку `createdb` пропустить. Во втором окне PowerShell из папки `frontend/`:

```powershell
npm ci
npx vite --host 127.0.0.1 --port 5173
```

Открыть `http://127.0.0.1:5173`, войти как `maxim` с паролем из `SCHEDULER_EDITOR_PASSWORD`. Локальные учётные данные для демонстрации на этом компьютере сохранены отдельно от Git в `C:\Users\maxim\Downloads\scheduler-login.txt`.

## Функции и права

Пользователь `maxim` после команды `seed_demo` является редактором. Он управляет преподавателями, группами, дисциплинами, аудиториями, доступными слотами и учебной нагрузкой; составляет расписание и меняет отдельные назначения. Обычный пользователь с `is_staff=False` может просматривать расписание, применять фильтры по группе и преподавателю и выгружать PDF. Учётные записи можно создать через Django Admin.

Сервер проверяет номер пары, уникальность исходных записей, занятость группы, преподавателя и аудитории и число назначений по нагрузке. Генератор ищет полный допустимый вариант с возвратом к предыдущему выбору, если первый путь не подошёл. Для слишком больших наборов установлен лимит поиска. После успешной генерации расписание сохраняется в PostgreSQL.

Проверки: `py -m pytest -q` и `py -m ruff check .` из `server/`, `npm run build` из `frontend/`. GitHub Actions выполняет их с временным PostgreSQL после push в `lab8`.
