# -*- coding: utf-8 -*-
"""
tao_toan_bo_hinh_va_bieu_do.py
Master script dieu phoi chay toan bo cac tien trinh:
1. python generate_charts.py      -> Sinh 10 bieu do ket qua (PNG 300 DPI & SVG)
2. python generate_diagrams.py    -> Sinh 7 so do kien truc (PNG 300 DPI & SVG)
3. python generate_drawio.py      -> Cap nhat cac file XML Draw.io
4. python generate_html_report.py -> Sinh file HTML truc quan hoa tuong tac
"""

import os
import sys
import subprocess

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

SCRIPTS = [
    ("1. Bieu do ket qua (Charts)", "generate_charts.py"),
    ("2. So do kien truc (Diagrams)", "generate_diagrams.py"),
    ("3. File Draw.io XML", "generate_drawio.py"),
    ("4. Trang HTML bao cao truc quan", "generate_html_report.py"),
]

def main():
    print("=" * 70)
    print("PCRS: TIEN TRINH TU DONG TAO TOAN BO HINH VE & BIEU DO THUC NGHIEM")
    print("- Dataset: Food.com & Zomato Dataset (Khong dung ReDial)")
    print("- Chuc nang: Khong co Dat ban (Chi gom Phan hoi r_t va Goi y I_K)")
    print("=" * 70)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    for desc, script_name in SCRIPTS:
        script_path = os.path.join(base_dir, script_name)
        print(f"\n[DANG CHAY] {desc} -> {script_name}...")
        res = subprocess.run([sys.executable, script_path], cwd=base_dir, capture_output=True, text=True, encoding='utf-8')
        if res.returncode == 0:
            print(f"[HOAN TAT] {desc} thanh cong!")
            if res.stdout:
                for line in res.stdout.strip().split('\n')[:4]:
                    print(f"   | {line}")
        else:
            print(f"[LOI] {desc} that bai:")
            print(res.stderr)
            sys.exit(1)

    print("\n" + "=" * 70)
    print("TAT CA HINH VE, BIEU DO VA FILE HTML DA DUOC TAO THANH CONG!")
    print(f"1. Thu muc chua anh PNG (300 DPI) & SVG: {os.path.join(base_dir, 'bao_cao', 'hinh_anh_moi')}")
    print(f"2. Thu muc chua file Draw.io:           {os.path.join(base_dir, 'drawio_diagrams')}")
    print(f"3. File HTML truc quan hoa:             {os.path.join(base_dir, 'bao_cao', 'visualization', 'bao_cao_hinh_bieu_do.html')}")
    print("=" * 70)

if __name__ == '__main__':
    main()
