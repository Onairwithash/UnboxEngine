@echo off
REM Start the Unbox Engine production stack (Docker, detached).
REM App: http://localhost:3000   API: http://localhost:8000/docs
REM Make sure LM Studio's local server is running on port 1234 first.

if not exist backend\.env copy backend\.env.example backend\.env >nul
if not exist screenshots mkdir screenshots

docker compose -f docker-compose.prod.yml up --build -d %*
echo.
echo Unbox Engine is starting. Open http://localhost:3000
echo Logs:  docker compose -f docker-compose.prod.yml logs -f
echo Stop:  docker compose -f docker-compose.prod.yml down
