# pkg-merge-python
Python rewrite of the original `pkg-merge` tool to merge PS4 PKG parts into a single PKG file.

## Usage
```bash
python pkg_merge.py <directory>
```

The directory should contain the root PKG file and its numbered parts. A merged file named
`<TITLE_ID>-merged.pkg` will be created alongside the original files.
