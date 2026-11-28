"""Citation-number instruction check (arm F3_v3) on the 4 scenarios whose rewrites came from unsupported markers."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_final2 as R
FLAG = {"enabled": True, "critic": True}
R.PLAN = [("F3_v3", FLAG, i, 0, False, 30) for i in ("C1_faulty_goods", "E2_multiturn_18_months", "E3_deduction_transitional", "H2_deposit_ew")]
if __name__ == "__main__":
    R.main()
