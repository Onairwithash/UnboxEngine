@echo off
REM Start the Unbox Engine development stack (Docker).
REM Frontend: http://localhost:3000   Backend: http://localhost:8001/docs
REM Selenium live view: http://localhost:7900 (password: secret)
REM Make sure LM Studio's local server is running on port 1234 first.

if not exist backend\.env copy backend\.env.example backend\.env >nul
if not exist screenshots mkdir screenshots

docker compose -f docker-compose.dev.yml up --build %*
