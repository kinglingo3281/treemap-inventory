"""Import offline review decisions and maintain local project records."""
import argparse
import csv
import json
from pathlib import Path

from .store import Journal, review


def export(s,folder):
    folder.mkdir(parents=True,exist_ok=False)
    rows = []
    for name,asset in sorted(s["assets"].items()):
        links = sorted(ref for ref,target in s["links"].items() if target==name)
        last = asset["inspections"][-1] if asset["inspections"] else {}
        rows.append([name,asset["active"],len(links),len(asset["inspections"]),
                     last.get("stem_count"),last.get("dbh_cm"),s["revision"]])
    with (folder/"assets.csv").open("x",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["asset","active","observations","inspections","stem_count","dbh_cm","revision"])
        writer.writerows(rows)
    (folder/"records.json").write_text(json.dumps(s,indent=2,allow_nan=False))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database",type=Path)
    p.add_argument("tenant")
    p.add_argument("project")
    commands = p.add_subparsers(dest="action",required=True)
    for action in ("import","record"):
        sub = commands.add_parser(action)
        sub.add_argument("request")
        sub.add_argument("revision",type=int)
        if action=="import":
            sub.add_argument("folder",type=Path)
        sub.add_argument("file",type=Path)
    commands.add_parser("show")
    commands.add_parser("export").add_argument("folder",type=Path)
    args = p.parse_args()
    db = Journal(args.database,args.tenant,args.project)
    if args.action=="show":
        print(json.dumps(db.read(),indent=2))
    elif args.action=="export":
        export(db.read(),args.folder)
    else:
        if args.action=="import":
            command = review(args.folder,args.file)
        else:
            command = json.loads(args.file.read_text())
            if command["type"]=="import":
                p.error("use import to verify evidence")
        print("Recorded revision",db.commit(args.request,args.revision,command))


if __name__ == "__main__":
    main()
