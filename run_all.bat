@echo off
rem Chay toan bo thuc nghiem bang .venv. Lenh nao da co ket qua se duoc bo qua (tru --force).
rem Cach dung: run_all.bat          chay day du
rem            run_all.bat smoke    chay thu vai epoch, ket qua vao results\smoke\
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  rem Worktree dung chung .venv cua thu muc goc repo
  if exist "..\..\..\.venv\Scripts\python.exe" (set "PY=..\..\..\.venv\Scripts\python.exe") else (
    echo Khong tim thay .venv\Scripts\python.exe & exit /b 1
  )
)

echo [1/8] Kiem tra GPU
"%PY%" -c "import torch; ok=torch.cuda.is_available(); print('torch', torch.__version__, 'CUDA', ok, torch.cuda.get_device_name(0) if ok else ''); raise SystemExit(0 if ok else 1)" || (echo Khong co GPU, dung lai. & exit /b 1)

echo [2/8] Kiem thu cong thuc
"%PY%" tests\test_core.py || exit /b 1

echo [3/8] Chuan bi du lieu
if not exist "data_processed\foodcom_k10.npz" "%PY%" -m crs.data --k 10 || exit /b 1
"%PY%" -m crs.run_redial stats || exit /b 1

if /i "%~1"=="smoke" (
  "%PY%" -m crs.run_rec train --k 10 --smoke --seeds 0 || exit /b 1
  echo Smoke test xong.
  exit /b 0
)

echo [4/8] Do sieu tham so tren validation (bo qua neu da co results\tuning_foodcom_k10.json)
if not exist "results\tuning_foodcom_k10.json" "%PY%" -u -m crs.run_rec tune --k 10 || exit /b 1

echo [5/8] Huan luyen va danh gia Food.com, nhieu seed
"%PY%" -u -m crs.run_rec train --k 10 --seeds 0 1 2 3 4 || exit /b 1
"%PY%" -u -m crs.run_rec ablation --k 10 --seeds 0 1 2 3 4 || exit /b 1
"%PY%" -m crs.run_rec report --k 10 || exit /b 1

echo [6/8] ReDial: do thi hoi thoai-phim va Recall@K khong dung LLM
if not exist "results\redial\graph\SimGCL_seed4.json" "%PY%" -u -m crs.run_redial train --seeds 0 1 2 3 4 || exit /b 1
"%PY%" -u -m crs.run_redial offline --seeds 0 1 2 3 4 || exit /b 1

echo [7/8] ReDial: sinh phan hoi Gemini (can GOOGLE_API_KEY trong .env; co cache, chay lai se tiep tuc)
"%PY%" -u -m crs.run_redial generate --n 200
"%PY%" -m crs.run_redial evaluate --n 200 || exit /b 1

echo [8/8] Ve bieu do vao results\figures\
"%PY%" -m crs.plots --k 10 || exit /b 1
echo Xong. Ket qua trong results\
endlocal
