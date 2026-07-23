@echo off
title 교내 문서 AI 검색기 Pro 실행기
cd /d "%~dp0"

echo ===================================================
echo 🚀 스마트 교내 문서 AI 검색기 Pro를 실행합니다...
echo ===================================================
echo.

python -m streamlit run app.py

if %errorlevel% neq 0 (
    echo.
    echo ❌ 실행 중 오류가 발생했습니다. 위 에러 메시지를 확인해 주세요.
    pause
)