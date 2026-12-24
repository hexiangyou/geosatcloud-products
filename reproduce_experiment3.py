"""Reproduce manuscript Figures 11/12 from an experiment metadata manifest."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path
from geosatcloud_exp3.pipeline import validate, process, verify_reference, write_json
from geosatcloud_exp3.plotting import plot_water, plot_vegetation

ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",type=Path,default=ROOT/"configs/experiment3_dataset.json")
    p.add_argument("--data-root",type=Path,required=True)
    p.add_argument("--output",type=Path,default=ROOT/"outputs/run1")
    p.add_argument("--case",choices=["all","water","vegetation"],default="all")
    p.add_argument("--dpi",type=int,default=600)
    p.add_argument("--verify-reference",action="store_true",help="Check against archived indices, masks, metrics and original 240-dpi figures")
    p.add_argument("--validate-only",action="store_true",help="Read metadata and raster headers, without writing outputs")
    a=p.parse_args()
    try:
        manifest=json.loads(a.manifest.read_text(encoding="utf-8-sig"))
        cases=manifest["cases"] if a.case=="all" else {a.case:manifest["cases"][a.case]}
        if a.dpi<600:raise ValueError("Use at least 600 dpi for these mixed imagery/annotation figures")
        metadata=validate(cases,a.data_root,a.output,a.verify_reference)
        if a.validate_only:
            print(json.dumps({"metadata_validation_passed":True,"cases":metadata},indent=2))
            return
        # A new directory prevents accidental replacement of inputs or previous runs.
        a.output.mkdir(parents=True,exist_ok=False)
        write_json(a.output/"resolved_metadata.json",metadata)
        reports=[]
        for name,c in cases.items():
            result=process(name,c,a.data_root,a.output/name)
            reference_png=a.data_root/c["reference"]["figure_png"] if a.verify_reference else None
            if name=="water":
                figure=plot_water(result["geology1"],result["sentinel2"],result["common"],
                                  result["plot_metadata"],a.output/name,a.dpi,reference_png)
            else:
                figure=plot_vegetation(result["geology1"],result["sentinel2"],result["common"],
                                      result["extent"],result["plot_metadata"],a.output/name,a.dpi,reference_png)
            checks=verify_reference(name,c,a.data_root,result,figure) if a.verify_reference else []
            report={"case":name,"metrics":result["metrics"],"figure":figure,
                    "reference_checks":checks,"reference_verified":bool(checks) and all(v["passed"] for v in checks)}
            write_json(a.output/name/"verification.json",report)
            reports.append(report)
        all_passed=all(r["reference_verified"] for r in reports) if a.verify_reference else None
        write_json(a.output/"run_summary.json",{"reference_verification_requested":a.verify_reference,
                   "all_reference_checks_passed":all_passed,"cases":reports})
        print(json.dumps({"output":str(a.output),"all_reference_checks_passed":all_passed,
                          "metrics":[r["metrics"] for r in reports]},indent=2))
        if all_passed is False:raise SystemExit(1)
    except (ValueError,KeyError,OSError,RuntimeError) as exc:
        p.exit(1,f"Error: {exc}\n")

if __name__=="__main__":
    main()
