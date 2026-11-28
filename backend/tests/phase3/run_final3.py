"""Confirmation pass of the final configuration (arm F3_v2), same scenarios as F3_final."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_final2 as R
FLAG = {"enabled": True, "critic": True}
R.PLAN = [("F3_v2", FLAG, i, 0, False, 30) for i in R.F.IDS]
if __name__ == "__main__":
    R.main()
