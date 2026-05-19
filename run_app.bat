@echo off
title Attendance System - AUTO START
echo [SYSTEM] Menunggu sistem stabil (10 detik)...
timeout /t 10 /nobreak >nul

cd /d "D:\magang\attendace-facerecognition-backup\dist\FaceAttendance"

echo [SYSTEM] Menjalankan Aplikasi Absensi...

start "" "FaceAttendance.exe"

exit