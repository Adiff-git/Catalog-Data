# Catalog data

This repository contains the 1,500-product DRAFT catalog seed and its 1,500 product images.

## Files for import

- `data/products.jsonl`, `data/variants.jsonl`, `data/specifications.jsonl`: catalog records and stable IDs.
- `data/category_mapping.json`: category IDs and paths.
- `data/approvals/amazon_import_approved_1500.csv`: approved SKU and demo price values for the full import.
- `images/product/<ASIN>.webp`: one product image per ASIN.
- `manifests/catalog_manifest.json`, `manifests/image_manifest.json`, `manifests/checksums.sha256`: identity, integrity, and image inventory.
- `scripts/validate_catalog.py`: local package validation used by the sibling Backend image importer.

After cloning, install Python 3 and Pillow, then run `python3 scripts/validate_catalog.py` from this repository. All 1,500 images are ordinary Git files; Git LFS is not required.

The full data import uses the sibling Backend-SWE `tools/catalog-import/amazon_import.py` with this repository as `--seed`, `data/approvals/amazon_import_approved_1500.csv` as `--approvals`, and `data/category_mapping.json` as `--categories`. The Backend importer needs its own dependencies and target database configuration. This seed supports the full 1,500-product import; stage 100 and 1,000 lists are not included.

`package_valid=true` and `ready_for_bootstrap=true` mean local bytes and mappings are consistent. The sibling Backend image importer reads `images/product/` and can upload them through its existing authenticated API when a target and credentials are supplied.

## LF-normalized bootstrap release

All tracked text uses LF; only Windows .bat/.cmd scripts retain CRLF. Binary and Git LFS content and filters are preserved. Artifacts demo-v1 through demo-v5 were re-frozen and approved with normalized source, migration, importer, lockfile, and startup fingerprints; demo-v6 is the new default. Full old/new digests are in demo-bootstrap/line-ending-release.json. The SQL text and all 30 logical Flyway checksums are unchanged. Existing databases are never reset or repaired by normalization, and completion metadata is not silently adopted by a different release. The pinned source commit is 89e3b6c5bc95b533386a349c65305613617d8709 on main. Publish main before this bootstrap release and the Backend consumer update.
