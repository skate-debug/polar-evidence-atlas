.PHONY: all build validate metadata candidate-metadata update update-cold-seeps update-global-cold-seeps update-arctic-voyages update-field-library field-library-report global-cold-seep-report arctic-voyage-report cold-seep-inventory cold-seep-references cold-seep-review-report update-dry-run review-report translations translation-check public-snapshot public-check refresh serve clean

.PHONY: field-full-text-report

all: validate build review-report cold-seep-inventory cold-seep-references cold-seep-review-report global-cold-seep-report arctic-voyage-report field-library-report field-full-text-report

validate:
	python3 scripts/validate.py
	python3 scripts/verify_arctic_voyages.py

build:
	python3 scripts/build.py

metadata:
	python3 scripts/enrich_metadata.py

candidate-metadata:
	python3 scripts/enrich_candidate_metadata.py

update:
	python3 scripts/update_candidates.py --since 2024-01-01

update-cold-seeps:
	python3 scripts/update_cold_seep_candidates.py

cold-seep-inventory:
	python3 scripts/update_cold_seep_candidates.py --export-only

cold-seep-references:
	python3 scripts/export_cold_seep_references.py

cold-seep-review-report:
	python3 scripts/report_cold_seep_reviews.py

global-cold-seep-report:
	python3 scripts/report_global_cold_seep_reviews.py

arctic-voyage-report:
	python3 scripts/curate_arctic_voyage_reviews.py

update-arctic-voyages:
	python3 scripts/update_arctic_voyage_candidates.py

update-global-cold-seeps:
	python3 scripts/update_global_cold_seep_candidates.py

# Two-tier field library: recent works plus highly cited classics (network).
update-field-library:
	python3 scripts/update_field_library.py

# Regenerate field-library CSV, summary and APA classics offline.
field-library-report:
	python3 scripts/update_field_library.py --report-only

field-full-text-report:
	python3 scripts/curate_field_reviews.py

update-dry-run:
	python3 scripts/update_candidates.py --since 2024-01-01 --dry-run

review-report:
	python3 scripts/review_candidates.py

translations:
	python3 scripts/update_zh_translations.py --generate

translation-check:
	python3 scripts/update_zh_translations.py

public-snapshot:
	python3 scripts/prepare_public_data.py

public-check:
	python3 scripts/prepare_public_data.py --check

refresh: metadata validate build review-report

serve:
	python3 -m http.server 8000

clean:
	python3 scripts/clean_generated.py
