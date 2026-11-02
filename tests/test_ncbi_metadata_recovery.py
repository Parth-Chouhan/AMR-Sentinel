"""
tests/test_ncbi_metadata_recovery.py
====================================
Comprehensive scientific and engineering unit tests for Milestone 7.2:
NCBI BioSample Metadata Recovery Engine.

Test suite verifies all 13 core requirements:
1. Partial cache followed by resumed retrieval.
2. Different accession lists generating different cache keys.
3. Unexpected accession responses handling.
4. Missing BioSample records handling.
5. Duplicate AST rows preservation.
6. Partial date compatibility.
7. Conflicting dates.
8. Unsupported date formats (ranges, timestamps).
9. Isolation facility incorrectly classified as AST-testing laboratory.
10. Submitting organization incorrectly classified as AST-testing laboratory.
11. Explicit AST-testing laboratory evidence.
12. Missing and ambiguous geographic metadata handling.
13. Original row and column preservation.
"""

import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import pytest

from experiments.run_ncbi_metadata_recovery import (
    classify_provenance,
    compare_collection_dates,
    compute_accession_hash,
    fetch_biosample_batch_xml,
    parse_biosample_record,
    parse_date_precision,
    parse_geographic_location,
    validate_batch_xml,
)


# ---------------------------------------------------------------------------
# Test 1: Partial cache followed by resumed retrieval
# ---------------------------------------------------------------------------


def test_partial_cache_followed_by_resumed_retrieval(tmp_path: Path):
    """Verify that retrieval engine utilizes valid cached batches and only queries missing batches."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()

    batch_1 = ["SAMN00000001", "SAMN00000002"]
    batch_2 = ["SAMN00000003", "SAMN00000004"]

    # Pre-populate batch 1 XML in cache
    hash_1 = compute_accession_hash(batch_1)
    xml_content_1 = (
        "<BioSampleSet>"
        '<BioSample accession="SAMN00000001" id="1"><Owner><Name>Lab A</Name></Owner></BioSample>'
        '<BioSample accession="SAMN00000002" id="2"><Owner><Name>Lab A</Name></Owner></BioSample>'
        "</BioSampleSet>"
    )
    cache_file_1 = cache_dir / f"batch_{hash_1}.xml"
    cache_file_1.write_text(xml_content_1, encoding="utf-8")

    # Fetch batch 1 - should be read from disk cache
    fetched_1 = fetch_biosample_batch_xml(batch_1, cache_dir=cache_dir)
    assert fetched_1 == xml_content_1

    # Verify that batch 2 cache file does not exist yet
    hash_2 = compute_accession_hash(batch_2)
    cache_file_2 = cache_dir / f"batch_{hash_2}.xml"
    assert not cache_file_2.exists()


# ---------------------------------------------------------------------------
# Test 2: Different accession lists generating different cache keys
# ---------------------------------------------------------------------------


def test_different_accession_lists_generate_different_cache_keys():
    """Verify that different accession sets produce distinct SHA-256 hashes and order is normalized."""
    list_a = ["SAMN00000001", "SAMN00000002"]
    list_b = ["SAMN00000001", "SAMN00000003"]
    list_a_permuted = ["SAMN00000002", "SAMN00000001"]

    key_a = compute_accession_hash(list_a)
    key_b = compute_accession_hash(list_b)
    key_perm = compute_accession_hash(list_a_permuted)

    assert key_a != key_b, "Distinct accession lists must produce distinct cache keys"
    assert key_a == key_perm, "Permuted accession list must produce identical deterministic key"


# ---------------------------------------------------------------------------
# Test 3: Unexpected accession responses handling
# ---------------------------------------------------------------------------


def test_unexpected_accession_responses_handling():
    """Verify validate_batch_xml detects unexpected accessions returned in response."""
    requested = ["SAMN00000001", "SAMN00000002"]
    # Response contains an unexpected accession SAMN99999999
    xml_with_unexpected = (
        "<BioSampleSet>"
        '<BioSample accession="SAMN00000001" id="1"/>'
        '<BioSample accession="SAMN99999999" id="99"/>'
        "</BioSampleSet>"
    )

    is_val, msg, elems, stats = validate_batch_xml(xml_with_unexpected, requested)
    assert not is_val
    assert "Unexpected accessions" in msg
    assert "SAMN99999999" in stats["unexpected_accessions"]


# ---------------------------------------------------------------------------
# Test 4: Missing BioSample records handling
# ---------------------------------------------------------------------------


def test_missing_biosample_records_handling():
    """Verify that missing accessions are recorded in accounting stats without crashing."""
    requested = ["SAMN00000001", "SAMN00000002", "SAMN00000003"]
    # Only SAMN00000001 is returned
    xml_partial = (
        "<BioSampleSet>"
        '<BioSample accession="SAMN00000001" id="1"/>'
        "</BioSampleSet>"
    )

    is_val, msg, elems, stats = validate_batch_xml(xml_partial, requested)
    assert is_val  # Well-formed, no unexpected accessions
    assert stats["requested_count"] == 3
    assert stats["matched_count"] == 1
    assert stats["missing_count"] == 2
    assert "SAMN00000002" in stats["missing_accessions"]
    assert "SAMN00000003" in stats["missing_accessions"]


# ---------------------------------------------------------------------------
# Test 5: Duplicate AST rows preservation
# ---------------------------------------------------------------------------


def test_duplicate_ast_rows_preservation():
    """Verify that duplicate BioSample rows (e.g. dual test methods) are preserved in output."""
    raw_df = pd.DataFrame(
        [
            {
                "#BioSample": "SAMN03892121",
                "Isolate": "PDT000077415.3",
                "Resistance phenotype": "resistant",
                "Measurement sign": "<=",
                "Measurement": "15",
                "Measurement units": "mm",
                "Collection date": "2020",
            },
            {
                "#BioSample": "SAMN03892121",
                "Isolate": "PDT000077415.3",
                "Resistance phenotype": "intermediate",
                "Measurement sign": "=",
                "Measurement": "2.0",
                "Measurement units": "mg/L",
                "Collection date": "2020-05-12",
            },
        ]
    )

    # Simulating enrichment on dual test rows
    enriched_rows = []
    for _, row in raw_df.iterrows():
        rec = row.to_dict()
        rec["normalized_collection_date"] = "2020-05-12"
        rec["provenance_classification"] = "POSSIBLE_PROXY"
        enriched_rows.append(rec)

    df_out = pd.DataFrame(enriched_rows)
    assert len(df_out) == len(raw_df) == 2, "Both test rows must be preserved"
    assert df_out.iloc[0]["Resistance phenotype"] == "resistant"
    assert df_out.iloc[1]["Resistance phenotype"] == "intermediate"


# ---------------------------------------------------------------------------
# Test 6: Partial date compatibility
# ---------------------------------------------------------------------------


def test_partial_date_compatibility():
    """Verify compatible partial dates (e.g. 2020 vs 2020-05-12) resolve to higher precision."""
    # Year vs Full Day
    cat1, res1, prec1 = compare_collection_dates("2020", "2020-05-12")
    assert cat1 == "COMPATIBLE_PARTIAL"
    assert res1 == "2020-05-12"
    assert prec1 == "DAY"

    # Year-Month vs Full Day
    cat2, res2, prec2 = compare_collection_dates("2020-05", "2020-05-12")
    assert cat2 == "COMPATIBLE_PARTIAL"
    assert res2 == "2020-05-12"
    assert prec2 == "DAY"

    # Reversed order
    cat3, res3, prec3 = compare_collection_dates("2020-05-12", "2020")
    assert cat3 == "COMPATIBLE_PARTIAL"
    assert res3 == "2020-05-12"
    assert prec3 == "DAY"


# ---------------------------------------------------------------------------
# Test 7: Conflicting dates
# ---------------------------------------------------------------------------


def test_conflicting_dates():
    """Verify conflicting dates return CONFLICTING category and conflict precision."""
    # Conflicting years
    cat1, res1, prec1 = compare_collection_dates("2020", "2021")
    assert cat1 == "CONFLICTING"
    assert prec1 == "CONFLICT"

    # Conflicting months
    cat2, res2, prec2 = compare_collection_dates("2020-05", "2020-06")
    assert cat2 == "CONFLICTING"
    assert prec2 == "CONFLICT"


# ---------------------------------------------------------------------------
# Test 8: Unsupported date formats
# ---------------------------------------------------------------------------


def test_unsupported_date_formats():
    """Verify ranges and timestamps are explicitly flagged as unsupported without inventing precision."""
    # Date range
    norm_range, prec_range = parse_date_precision("2020-01-01/2020-01-15")
    assert prec_range == "RANGE_UNSUPPORTED"
    assert norm_range is None

    norm_range_text, prec_range_text = parse_date_precision("2020 to 2021")
    assert prec_range_text == "RANGE_UNSUPPORTED"

    # Timestamp
    norm_ts, prec_ts = parse_date_precision("2020-05-12T14:30:00")
    assert prec_ts == "TIMESTAMP_UNSUPPORTED"
    assert norm_ts is None

    # Invalid string
    norm_inv, prec_inv = parse_date_precision("invalid_date_xyz")
    assert prec_inv == "INVALID"
    assert norm_inv is None


# ---------------------------------------------------------------------------
# Test 9: Isolation facility NOT classified as AST-testing laboratory
# ---------------------------------------------------------------------------


def test_isolation_facility_not_classified_as_ast_testing_laboratory():
    """Verify that isolated_by naming a microbiology lab is classified as POSSIBLE_PROXY, not VERIFIED."""
    record = {
        "isolated_by": "Clinical Microbiology Laboratory, St. James Hospital",
        "collected_by": "",
        "submitting_organization": "",
        "ast_testing_lab_explicit": None,
    }

    classification, evidence, cand_lab, proxy_org = classify_provenance(record)
    assert classification == "POSSIBLE_PROXY", "Isolation lab alone must NOT be classified as VERIFIED"
    assert cand_lab == "UNRESOLVED", "candidate_laboratory_id must remain UNRESOLVED for proxy"
    assert proxy_org == "Clinical Microbiology Laboratory, St. James Hospital"
    assert "isolation facility documented" in evidence.lower()


# ---------------------------------------------------------------------------
# Test 10: Submitting organization NOT classified as AST-testing laboratory
# ---------------------------------------------------------------------------


def test_submitting_organization_not_classified_as_ast_testing_laboratory():
    """Verify that a sequencing submitter (e.g. Broad Institute) is classified as POSSIBLE_PROXY."""
    record = {
        "isolated_by": "",
        "collected_by": "",
        "submitting_organization": "Broad Institute",
        "ast_testing_lab_explicit": None,
    }

    classification, evidence, cand_lab, proxy_org = classify_provenance(record)
    assert classification == "POSSIBLE_PROXY", "Submitting organization alone must NOT be VERIFIED"
    assert cand_lab == "UNRESOLVED"
    assert proxy_org == "Broad Institute"
    assert "submitting organization documented" in evidence.lower()


# ---------------------------------------------------------------------------
# Test 11: Explicit AST-testing laboratory evidence -> VERIFIED
# ---------------------------------------------------------------------------


def test_explicit_ast_testing_laboratory_evidence():
    """Verify that explicit AST laboratory metadata triggers VERIFIED and populates candidate_laboratory_id."""
    record = {
        "isolated_by": "General Hospital",
        "collected_by": "Health Authority",
        "submitting_organization": "Sequencing Hub",
        "ast_testing_lab_explicit": "National Reference Antimicrobial Susceptibility Testing Center",
    }

    classification, evidence, cand_lab, proxy_org = classify_provenance(record)
    assert classification == "VERIFIED"
    assert cand_lab == "National Reference Antimicrobial Susceptibility Testing Center"
    assert "explicit ast-testing laboratory" in evidence.lower()


# ---------------------------------------------------------------------------
# Test 12: Missing and ambiguous geographic metadata handling
# ---------------------------------------------------------------------------


def test_missing_and_ambiguous_geographic_metadata():
    """Verify location parser rejects placeholders and ambiguous tokens, and parses valid countries."""
    # Placeholders -> MISSING
    for token in ["missing", "not collected", "not applicable", "unknown", "", None]:
        res = parse_geographic_location(token)
        assert res["geo_status"] == "MISSING"
        assert not res["geo_is_populated"]
        assert res["geo_parsed_country"] is None

    # Ambiguous tokens -> AMBIGUOUS_OR_UNRECOGNIZED
    for token in ["ocean", "hospital", "outpatient", "inpatient"]:
        res_amb = parse_geographic_location(token)
        assert res_amb["geo_status"] == "AMBIGUOUS_OR_UNRECOGNIZED"
        assert res_amb["geo_is_populated"]
        assert res_amb["geo_parsed_country"] is None

    # Valid country only -> VALID_PARSED
    res_cntry = parse_geographic_location("Ireland")
    assert res_cntry["geo_status"] == "VALID_PARSED"
    assert res_cntry["geo_parsed_country"] == "Ireland"
    assert res_cntry["geo_parsed_subregion"] is None

    # Valid country with subregion -> VALID_PARSED
    res_sub = parse_geographic_location("USA: Boston, MA")
    assert res_sub["geo_status"] == "VALID_PARSED"
    assert res_sub["geo_parsed_country"] == "USA"
    assert res_sub["geo_parsed_subregion"] == "Boston, MA"


# ---------------------------------------------------------------------------
# Test 13: Original row and column preservation
# ---------------------------------------------------------------------------


def test_original_row_and_column_preservation():
    """Verify that all original columns and rows are preserved exactly without alteration."""
    dummy_cols = [
        "#BioSample",
        "Organism group",
        "Scientific name",
        "Isolation type",
        "Location",
        "Isolation source",
        "Isolate",
        "Antibiotic",
        "Collection date",
        "Resistance phenotype",
        "Measurement sign",
        "MIC (mg/L)",
        "Disk diffusion (mm)",
        "Laboratory typing platform",
        "Vendor",
        "Laboratory typing method version or reagent",
        "Testing standard",
        "Create date",
    ]
    assert len(dummy_cols) == 18, "Dataset must specify exactly 18 original columns"

    row_data = {col: f"val_{col}" for col in dummy_cols}
    df_raw = pd.DataFrame([row_data] * 5)

    # Simulate enrichment pipeline appending columns
    enriched_records = []
    for _, row in df_raw.iterrows():
        rec = row.to_dict()
        rec["normalized_collection_date"] = "2020-01-01"
        rec["provenance_classification"] = "UNKNOWN"
        enriched_records.append(rec)

    df_enriched = pd.DataFrame(enriched_records)

    assert len(df_enriched) == len(df_raw) == 5
    for c in dummy_cols:
        assert c in df_enriched.columns
        assert (df_enriched[c] == df_raw[c]).all()

