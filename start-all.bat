@echo off
chcp 65001 >nul
title lilishop 一键启动
echo ============================================
echo  lilishop 本地环境一键启动
echo  前提：MySQL84 服务已启动（Windows 服务自启）
echo ============================================

set JAVA=C:\Program Files\Microsoft\jdk-21.0.13.21-hotspot\bin\java.exe
set BACKEND=E:\BUILD_SOFT_PROJECT\plilishop\lilishop-master\lilishop-master
set UI=E:\BUILD_SOFT_PROJECT\plilishop\lilishop-ui\lilishop-ui-master

REM ---------- 1. Redis（先探活，没起才启动）----------
E:\tools\redis\redis-cli.exe ping 2>nul | findstr PONG >nul
if errorlevel 1 (
    echo [启动 Redis...]
    start "redis" /min cmd /c "cd /d D:\tools\redis && redis-server.exe redis.windows.conf"
    timeout /t 3 /nobreak >nul
) else (
    echo [Redis 已在运行]
)

REM ---------- 2. 后端三件套（先探活，没起才启动）----------
curl -s -o nul -m 3 http://127.0.0.1:8887/actuator/health | findstr UP >nul 2>&1 || (
    echo [启动 manager-api :8887]
    start "manager-api-8887" /min cmd /c "cd /d %BACKEND%\manager-api && "%JAVA%" -jar target\manager-api-4.3.jar"
)
curl -s -o nul -m 3 http://127.0.0.1:8888/actuator/health | findstr UP >nul 2>&1 || (
    echo [启动 buyer-api :8888]
    start "buyer-api-8888" /min cmd /c "cd /d %BACKEND%\buyer-api && "%JAVA%" -jar target\buyer-api-4.3.jar"
)
curl -s -o nul -m 3 http://127.0.0.1:8885/actuator/health | findstr UP >nul 2>&1 || (
    echo [启动 im-api :8885]
    start "im-api-8885" /min cmd /c "cd /d %BACKEND%\im-api && "%JAVA%" -jar target\im-api-4.3.jar"
)

REM ---------- 3. 前端三件套（先探活，没起才启动）----------
curl -s -o nul -m 3 -w "%%{http_code}" http://127.0.0.1:10003/ 2>nul | findstr 200 >nul || (
    echo [启动 平台管理后台 :10003]
    start "manager-ui-10003" /min cmd /c "cd /d %UI%\manager && pnpm dev"
)
curl -s -o nul -m 3 -w "%%{http_code}" http://127.0.0.1:10002/ 2>nul | findstr 200 >nul || (
    echo [启动 商家后台 :10002]
    start "seller-ui-10002" /min cmd /c "cd /d %UI%\seller && npm run dev"
)
curl -s -o nul -m 3 -w "%%{http_code}" http://127.0.0.1:10000/ 2>nul | findstr 200 >nul || (
    echo [启动 PC商城 :10000]
    start "buyer-ui-10000" /min cmd /c "cd /d %UI%\buyer && pnpm dev"
)

echo.
echo ============================================
echo  全部启动指令已发出（后端约 40 秒就绪）
echo  访问地址：
echo   平台管理后台  http://localhost:10003   admin / 123456
echo   商家后台      http://localhost:10002   15810610731 / 123456
echo   PC 商城       http://localhost:10000   15810610731 / 123456
echo  关闭全部：关掉各最小化窗口即可
echo ============================================
pause
