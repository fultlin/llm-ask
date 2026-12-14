# Домашнее задание № 2 — микросервис для запросов к LLM

## Запуск в Docker

В корне проекта скопируйте `.env.example` в `.env` (`Copy-Item .env.example .env` в PowerShell или `cp .env.example .env` в Bash). Заполните значения для вашего провайдера.

| Переменная | Значение |
| --- | --- |
| `OPENAI_BASE_URL` | Базовый URL API, например `https://api.openai.com/v1`. Сервис сам добавляет `/chat/completions`. |
| `OPENAI_MODEL` | Идентификатор модели у провайдера. |
| `OPENAI_API_KEY` | Ключ API. Оставьте пустым, если локальный сервер работает без авторизации. |

```sh
docker build -t llm-ask .
docker run --rm --name llm-ask -p 5555:5555 --env-file .env llm-ask
```

## Запуск с локальной моделью

Запустите локальный сервер модели с OpenAI-совместимым эндпоинтом `/v1/chat/completions`. В `.env` укажите идентификатор модели, который принимает этот сервер, и ключ, если сервер требует авторизацию.

### Сервер модели запущен на компьютере

В Docker Desktop укажите в `OPENAI_BASE_URL` адрес хоста, например `http://host.docker.internal:8000/v1`. Замените `8000` на порт сервера модели и запустите микросервис обычной командой из раздела «Запуск в Docker».

### Сервер модели запущен в Docker

Создайте общую сеть один раз и подключите к ней контейнер модели. В примере контейнер модели называется `local-llm`, а сеть — `llm-local`.

```powershell
docker network create llm-local
docker network connect llm-local local-llm
```

В `OPENAI_BASE_URL` укажите имя контейнера модели и порт, на котором API слушает **внутри** контейнера. Например, `http://local-llm:8000/v1`. Подставьте имя и порт своего сервера.

Запустите микросервис в той же сети. Указывайте `--network llm-local` при каждом создании контейнера, чтобы микросервис мог найти сервер модели по имени.

```powershell
docker run --rm --name llm-ask -p 5555:5555 --network llm-local --env-file .env llm-ask
```

## Проверка

В другом терминале Bash выполните команду.

```sh
curl -X POST http://localhost:5555/ask -H 'Content-Type: application/json' -d '{"query":"почему трава зелёная"}'
```

В PowerShell можно использовать `Invoke-RestMethod`.

```powershell
Invoke-RestMethod -Uri http://localhost:5555/ask -Method Post -ContentType 'application/json; charset=utf-8' -Body '{"query":"почему трава зелёная"}'
```

Пустой запрос или некорректный JSON возвращает `400 Bad Request`. Если API модели недоступен или не возвращает текст, сервис отвечает `502 Bad Gateway`.
