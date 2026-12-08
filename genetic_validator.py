import re
from hgnc_validator import validate_gene_code
from hgvs_validator import (
    validate_hgvs_structure,
    validate_hgvs_with_mutalyzer,
)

# Candidate gene symbols must start with a letter and contain letters, numbers, or hyphens.
GENE_CANDIDATE_PATTERN = re.compile(
    r"\b[A-Za-z][A-Za-z0-9-]{1,20}\b"
)

genetic_cache = {}


# def normalize_gene_candidate(value):
#     """
#     Remove common extraction artifacts from a possible gene symbol.
#     """

#     value = str(value).strip()

#     value = re.sub(
#         r"\b(gene|positive|negative|pos|neg)\b",
#         "",
#         value,
#         flags=re.IGNORECASE,
#     )

#     value = value.replace("+", "")
#     value = value.strip(" ,;:()[]")
#     value = value.upper()

#     return value

def validate_genetic_value(value):
    """
    Validate a genetic value as an HGVS description or gene symbol.

    If the value matches the basic HGVS structure, it is validated with
    Mutalyzer. Otherwise, it is validated as a gene symbol with HGNC.

    Args:
        value: Genetic value extracted from the input JSON.

    Returns:
        Dictionary containing the value type and validation result.
    """

    value = str(value).strip()
    cache_key = value.casefold()

    if cache_key in genetic_cache:
        return genetic_cache[cache_key]

    if value == "":
        result = {
            "input": value,
            "type": "unknown",
            "valid": False,
            "error": "Empty genetic value",
        }
        genetic_cache[cache_key] = result
        return result

    matches_hgvs_structure, _ = validate_hgvs_structure(value)

    # Correct HGVS
    if matches_hgvs_structure:
        validation_result = validate_hgvs_with_mutalyzer(value)

        result = {
            "input": value,
            "type": "HGVS",
            "valid": validation_result.get("apiValid", False),
            "validation": validation_result,
        }
        genetic_cache[cache_key] = result
        return result        

    # Other genetic symbols
    candidates = extract_gene_candidates(value)
    gene_results = []

    for candidate in candidates:
        validation = validate_gene_code(candidate["normalizedCandidate"])

        gene_results.append({
            "candidate": candidate["candidate"],
            "normalizedCandidate": candidate["normalizedCandidate"],
            "valid": validation.get("valid", False),
            "validation": validation,
        })

    valid_genes = [
        result
        for result in gene_results
        if result["valid"]
    ]

    result = {
        "input": value,
        "type": "gene_text",
        "valid": len(valid_genes) > 0,
        "genes": valid_genes,
        "rejectedCandidates": [
            result
            for result in gene_results
            if not result["valid"]
        ],
    }

    if not candidates:
        result["error"] = "No possible gene symbols were found"

    elif not valid_genes:
        result["error"] = "No extracted candidate was validated by HGNC"

    genetic_cache[cache_key] = result
    return result

def extract_gene_candidates(text):
    """
    Extract possible gene symbols from genetic text.

    Args:
        text: Genetic text that may contain one or more gene symbols.

    Returns:
        List containing original and normalized candidates.
    """

    text = str(text).strip()
    matches = GENE_CANDIDATE_PATTERN.findall(text)

    candidates = []
    seen_candidates = set()

    for match in matches:
        normalized_candidate = normalize_gene_candidate(match)

        if not is_possible_gene_candidate(normalized_candidate):
            continue

        if normalized_candidate in seen_candidates:
            continue

        candidates.append({
            "candidate": match,
            "normalizedCandidate": normalized_candidate,
        })

        seen_candidates.add(normalized_candidate)

    return candidates


def normalize_gene_candidate(candidate):
    """
    Normalize common gene-symbol spelling variations.

    Args:
        candidate: Possible gene symbol extracted from the text.

    Returns:
        Normalized candidate.
    """

    candidate = str(candidate).strip().upper()

    # Normalize forms such as FGF-14 to FGF14.
    if re.fullmatch(r"[A-Z]+-[0-9]+", candidate):
        candidate = candidate.replace("-", "")

    return candidate


def is_possible_gene_candidate(candidate):
    """
    Check whether a candidate should be submitted to HGNC.

    Args:
        candidate: Normalized possible gene symbol.

    Returns:
        True if the candidate should be checked with HGNC.
    """

    if candidate == "":
        return False

    # Exclude ordinary words containing only lowercase/uppercase letters.
    # Most extracted gene candidates should contain a number or be written
    # as a short uppercase symbol.
    if candidate.isalpha() and len(candidate) > 8:
        return False

    return True