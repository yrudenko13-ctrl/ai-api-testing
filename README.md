# Swagger Petstore CRUD Regression

Навчальна API-регресія для Swagger Petstore v3. Postman Collection v2.1 послідовно створює, читає, оновлює та видаляє одну синтетичну тварину, а потім перевіряє, що вона недоступна. Колекція містить 18 перевірок `pm.test()`.

## Відповідність OpenAPI

Шляхи в таблиці включають префікс сервера `/api/v3`. Контракт звірено з офіційним вихідним OpenAPI Swagger Petstore (OpenAPI 3.0.4, версія API `1.0.30-SNAPSHOT`). [Вихідний OpenAPI](https://github.com/swagger-api/swagger-petstore/blob/master/src/main/resources/openapi.yaml) · [OpenAPI розгортання](https://petstore3.swagger.io/api/v3/openapi.json)

| Запит | Метод і шлях | Операція OpenAPI | Очікування сценарію | Інші описані відповіді |
| --- | --- | --- | --- | --- |
| CREATE | POST `/api/v3/pet` | [addPet](https://petstore3.swagger.io/#/pet/addPet) | `200` і JSON `Pet` із переданими значеннями | `400`, `422`, `default` |
| GET | GET `/api/v3/pet/{petId}` | [getPetById](https://petstore3.swagger.io/#/pet/getPetById) | `200` і JSON `Pet` із початковими значеннями | `400`, `404`, `default` |
| UPDATE | PUT `/api/v3/pet` | [updatePet](https://petstore3.swagger.io/#/pet/updatePet) | `200` і JSON `Pet` з тим самим ID та оновленими полями | `400`, `404`, `422`, `default` |
| GET AFTER UPDATE | GET `/api/v3/pet/{petId}` | [getPetById](https://petstore3.swagger.io/#/pet/getPetById) | `200` і JSON `Pet` зі збереженими змінами | `400`, `404`, `default` |
| DELETE | DELETE `/api/v3/pet/{petId}` | [deletePet](https://petstore3.swagger.io/#/pet/deletePet) | `200` | `400`, `default` |
| VERIFY DELETION | GET `/api/v3/pet/{petId}` | [getPetById](https://petstore3.swagger.io/#/pet/getPetById) | `404` | `200`, `400`, `default` |

- POST і PUT вимагають тіло `Pet`. Колекція надсилає `Content-Type: application/json` і запитує JSON через `Accept: application/json`. Обов'язкові поля `Pet` — рядок `name` і масив рядків `photoUrls`. Специфікація не задає мінімальної кількості елементів масиву, тому сценарій передає `[]`.
- `Pet.id` має тип `integer (int64)`. Для GET і DELETE параметр шляху `petId` обов'язковий і має той самий тип. Колекція використовує додатне ціле число в безпечному діапазоні JavaScript.
- `Pet.status` допускає `available`, `pending` або `sold`. Схема позначає `id` і `status` як необов'язкові поля моделі. Сценарій передає їх і перевіряє їхні значення для кореляції запису та перевірки оновлення.
- OpenAPI не задає схеми тіла успішної відповіді DELETE або відповіді GET зі статусом `404`. Для цих відповідей колекція перевіряє статус.

## Змінні

| Змінна | Область | Значення |
| --- | --- | --- |
| `baseUrl` | Середовище, з типовим значенням у колекції | `https://petstore3.swagger.io` без кінцевого слеша |
| `petId` | Колекція | ID із підтвердженої відповіді CREATE |
| `petName` | Колекція | Початкове синтетичне ім'я |
| `petStatus` | Колекція | Початковий статус `available` |
| `updatedPetName` | Колекція | Синтетичне ім'я після UPDATE |
| `updatedPetStatus` | Колекція | Статус після UPDATE, `pending` |

CREATE ініціалізує дані нового запуску. ID для POST зберігається в локальній змінній `requestedPetId`. Подальші запити використовують `petId`, лише коли CREATE підтвердив ID, ім'я та статус. Якщо CREATE не підтвердив запис, решта запитів пропускається, а його невдалі перевірки залишаються у звіті. Очікувані значення UPDATE формуються до відправлення й використовуються також у GET AFTER UPDATE.

## Запуск у Postman

1. Імпортуйте `postman/Petstore_CRUD.postman_collection.json` та `postman/Petstore.postman_environment.json` через **Import**.
2. Виберіть середовище **Swagger Petstore**.
3. Відкрийте **Run collection** і запустіть усі шість запитів від CREATE в заданому порядку.

## Запуск через Newman

У корені репозиторію виконайте наведені команди. Перевірено з Node.js 24 та npm 11. Команда `npm test` надсилає CRUD-запити до публічного Swagger Petstore і змінює тестовий запис у ньому.

```bash
npm ci
npm test
```

Newman друкує CLI-звіт і записує JSON у `reports/newman.json`, JUnit XML у `reports/newman.xml` та HTML у `reports/html/index.html`. HTML-файл можна відкрити в браузері, щоб побачити кількість запитів, перевірок і помилок. Невдала перевірка дає ненульовий код завершення. Для власного тестового сервера з таким самим API передайте його адресу через `npm test -- --env-var "baseUrl=http://127.0.0.1:8080"`.

## HTML-звіт на GitHub

- У репозиторії відкрийте **Settings → Pages → Build and deployment** й один раз виберіть **GitHub Actions** у полі **Source**.
- Відкрийте **Actions → Jira-gated Petstore regression**, виберіть потрібний прогін і завантажте `petstore-html-report` у розділі **Artifacts**. Розпакуйте архів і відкрийте `index.html`.
- Після прогону на `main` посилання на опублікований звіт з’явиться в job **Publish report to GitHub Pages**. Pages показує звіт останнього опублікованого прогону, а артефакти зберігаються окремо для кожного запуску.
- Якщо Newman сформував HTML і повернув помилку через невдалі перевірки, прогін позначається як невдалий, а звіт усе одно завантажується й публікується для `main`. Якщо збій стався до створення HTML, публікація пропускається.

## Запуск за подією Jira

Workflow **Jira-gated Petstore regression** запускається, коли `KAN-4` переходить у **Ready for QA** і Jira Automation надсилає подію `jira-ready-for-qa` до GitHub. Розкладу немає. Ручний запуск доступний через **Actions → Jira-gated Petstore regression → Run workflow** після злиття в `main`.

### Одноразове налаштування Jira Automation

1. У проєкті **KAN** відкрийте **Project settings → Automation** і створіть правило з тригером **Issue transitioned**. У полі **To status** виберіть **Ready for QA**.
2. Додайте умову **JQL condition** із запитом `key = KAN-4 AND labels = "api-testing"`.
3. Додайте дію **Send web request**. Виберіть метод `POST`, URL `https://api.github.com/repos/yrudenko13-ctrl/ai-api-testing/dispatches` і тіло **Custom data**.

   ```json
   {
     "event_type": "jira-ready-for-qa",
     "client_payload": {"issue_key": "KAN-4"}
   }
   ```

4. Додайте заголовки `Content-Type: application/json`, `Accept: application/vnd.github+json` і `Authorization: Bearer <GitHub token>`. Використайте fine-grained GitHub token, обмежений репозиторієм `ai-api-testing`, із дозволом **Contents: Read and write**. Позначте заголовок Authorization як **Hidden**. Зберігайте токен лише в прихованому заголовку правила.
5. Увімкніть правило після злиття PR, коли готові до реального прогону. Під час дозволеного тесту перевірте, що Jira Automation отримала відповідь `204` і в GitHub Actions з’явився прогін із подією `repository_dispatch`.

### Перевірка перед Newman

Для події Jira workflow запитує `KAN-4` напряму через Jira REST API і перевіряє її поточний статус та мітку. Для ручного запуску використовується `POST /rest/api/3/search/jql` із JQL `project = KAN AND labels = "api-testing" AND status = "Ready for QA"`. Jira автентифікується через GitHub Secrets `JIRA_BASE_URL`, `JIRA_EMAIL` і `JIRA_API_TOKEN`. GitHub і Jira використовують окремі облікові дані для двох напрямків інтеграції.

У логах перевірки буде кількість збігів і рішення `Run` або `Skip`. Нуль збігів пропускає Newman. Помилка API завершує перевірку Jira зі статусом **Failed** і пропускає Newman. За наявності збігу Newman виконає CRUD-запити до публічного Petstore. Якщо `KAN-4` була серед збігів на початку прогону на `main`, після успіху Newman і публікації HTML workflow ще раз перевірить задачу і переведе її в `Done`, якщо вона досі відповідає умовам і Jira дозволяє перехід. Після успішного прогону workflow прикріпить HTML-звіт до задачі та додасть коментар із прямим посиланням на GitHub Pages і посиланням на архів саме цього прогону. Коментар і звіт додаються також тоді, коли статус задачі змінився під час прогону. Обліковому запису Jira потрібні дозволи **Create Attachments**, **Add Comments** і **Transition Issues**. Якщо прикріплення звіту або додавання коментаря не вдасться, job завершиться з помилкою.

## Обмеження і Needs Clarification

- **Автентифікація.** OpenAPI оголошує OAuth2 для POST, PUT і DELETE та альтернативу API key або OAuth2 для GET. Колекція не містить облікових даних. Застосування цих вимог у публічному демо потребує підтвердження під час дозволеного запуску. Параметр заголовка `api_key` у DELETE описаний як необов'язковий окремо від OAuth2.
- **Тіло DELETE.** Для `200` документується статус і опис «Pet deleted». Наявність або формат тіла потребують уточнення, якщо на них має спиратися клієнт.
- **Спільне середовище.** Випадковий ID зменшує ймовірність конфлікту. Інші користувачі або скидання демо можуть змінити дані під час тесту. Перерваний запуск або невдале видалення можуть залишити запис. Якщо після DELETE GET поверне щось інше за `404`, Newman зафіксує невдалу перевірку.
