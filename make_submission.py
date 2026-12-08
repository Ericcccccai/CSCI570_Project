#!/usr/bin/env python3
"""Package the reviewed C++ submission locally; never commit the resulting ZIP."""

import argparse
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def add_submission_file(archive, source, destination):
    """Store Linux file modes, even when the archive is built on Windows."""
    is_script = source.suffix == ".sh"
    data = source.read_bytes()
    if is_script:
        data = data.replace(b"\r\n", b"\n")
    info = ZipInfo.from_file(source, destination)
    info.create_system = 3  # Unix: extractors honor the mode below.
    info.external_attr = (0o100755 if is_script else 0o100644) << 16
    info.compress_type = ZIP_DEFLATED
    archive.writestr(info, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True,
                        help="private, reviewed Summary.pdf with team IDs and contribution")
    parser.add_argument("usc_ids", nargs="+", help="10-digit USC IDs for all teammates")
    args = parser.parse_args()
    ids = args.usc_ids
    if (not 4 <= len(ids) <= 6 or len(set(ids)) != len(ids)
            or not all(re.fullmatch(r"[0-9]{10}", item) for item in ids)):
        parser.error("provide four to six distinct 10-digit USC IDs")
    root = Path(__file__).resolve().parent
    report = args.report.resolve()
    if report == root / "Summary.pdf" or report.name != "Summary.pdf" or not report.is_file():
        parser.error("provide the private, reviewed Summary.pdf, not the tracked draft")
    with report.open("rb") as source:
        if source.read(5) != b"%PDF-":
            parser.error("report must be a PDF")
    sources = ("basic.cpp", "efficient.cpp", "basic.sh", "efficient.sh")
    for name in sources:
        if not (root / name).is_file():
            parser.error(f"missing source: {name}")
    team = "_".join(ids)
    output = Path(team + ".zip")
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name in sources:
            add_submission_file(archive, root / name, f"{team}/{name}")
        add_submission_file(archive, report, f"{team}/Summary.pdf")
    print(output)


if __name__ == "__main__":
    main()
