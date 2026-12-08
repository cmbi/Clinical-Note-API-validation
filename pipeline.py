from genetic_validator import validate_genetic_value
from ontology_validator import validate_ontology_term
from config import ONTOLOGY_VALIDATION_FIELDS

def validate_clinical_notes(json_data):
    """
    Validate all clinical notes in the input JSON.

    Args:
        json_data: A list of clinical-note dictionaries.

    Returns:
        validated_notes, error_summary
    """
    ## Initialise variables
    # If file is a dictionary, convert it to a list
    if isinstance(json_data, dict):
        json_data = [json_data]

    validated_notes = []
    error_summary = {
        "invalidGeneticDiagnosis": [],
        "unknownOntologyTerms": [],
    }

    # Validate each clinical note
    for clinical_note in json_data:

        validated_note = validate_single_clinical_note(clinical_note)
        validated_notes.append(validated_note)

        subject = clinical_note.get("id")
        ontology_data = validated_note["ontologyData"]

        for genetic_result in ontology_data["genetic_diagnosis"]:
            if not genetic_result.get("valid"):
                error_summary["invalidGeneticDiagnosis"].append({
                    "id": subject,
                    **genetic_result,
                })

        for field_name, field_results in ontology_data["ontologyFields"].items():
            for ontology_result in field_results:
                if not ontology_result.get("valid"):
                    error_summary["unknownOntologyTerms"].append({
                        "id": subject,
                        "jsonProperty": field_name,
                        **ontology_result,
                    })

    return validated_notes, error_summary


def validate_single_clinical_note(clinical_note):
    """
    Get information from structured data in structured fields

    Args:
        clinical_note: A single clinical note from the input

    Returns:
        Dictionary with the Gene data and patient data validated
    """
    # By default, there is always 1 element in the list
    # Therefore, always take the first one

    genetic_values = clean_list(clinical_note.get("genetic_diagnosis"))

    genetic_results = []
    for genetic_value in genetic_values:
        genetic_results.append(validate_genetic_value(genetic_value))

    ontology_results = validate_ontology_fields(clinical_note)


    return {
        **clinical_note,
        "ontologyData": {
            "genetic_diagnosis": genetic_results,
            "ontologyFields": ontology_results,
        },
    }

def validate_ontology_fields(structured_data_values):
    """
    Validate JSON properties configured in ONTOLOGY_VALIDATION_FIELDS.

    Args:
        structured_data_values: Structured fields in the dictionary

    Returns:
        Dictionary with validation results grouped by JSON property name.
    """

    ontology_results = {}

    for field_config in ONTOLOGY_VALIDATION_FIELDS:
        field_property = field_config["field"]
        ontology = field_config["ontology"]

        # For each value in the clinical note realted to the property
        values_property = structured_data_values.get(field_property)
        values_property = clean_list(values_property)

        ontology_results[field_property] = []

        for keyword in values_property:
            ontology_results[field_property].append(
                validate_ontology_term(
                    keyword=keyword,
                    ontology=ontology
                )
            )

    return ontology_results

def clean_list(value):
    """
    Convert structured filed into a clean list of strings.

    Args:
        value: Value extracted from an structured field

    Returns:
        output: List of cleaned string values or empty list (if values are not correct)
    """

    if value is None:
        return []

    # Convert one string into a one-element list
    if isinstance(value, str):
        value = value.strip()

        if value == "" or value.upper() in {
            "NA",
            "NULL",
            "NONE"
        }:
            return []

        return [value]

# Clean values when the property already contains a list
    if isinstance(value, list):
        output = []

        for item in value:
            if item is None:
                continue

            item = str(item).strip()

            if item != "" and item.upper() not in {
                "NA",
                "NULL",
                "NONE"
            }:
                output.append(item)

        return output

    # Convert other scalar values into strings
    return [str(value).strip()]