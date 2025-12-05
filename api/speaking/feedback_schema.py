"""
Feedback schema and validation for run-level final feedback.

This module defines the schema and validation for final_feedback_json
stored on the Run model.
"""

from typing import Dict, Any


class ValidationError(Exception):
    """Custom exception for feedback JSON validation errors."""
    pass


def validate_final_feedback_json(data: dict) -> dict:
    """
    Validate final feedback JSON for a Run.

    Expected shape:
    {
      "perPart": {
        "<partNumber>": {
          "feedback": {
            "fluency": str,
            "vocab": str,
            "grammar": str,
            "pronunciation": str
          }
        },
        ...
      },
      "runFeedback": {
        "overallComment": str
      }
    }

    - partNumber keys are strings like "1", "2", "3".
    - All feedback strings should be non-empty (after strip()).
    - It's allowed to have fewer parts than 3.
    - Raises ValidationError if structure is invalid.
    Returns the cleaned dict if valid.
    """
    if not isinstance(data, dict):
        raise ValidationError("final_feedback_json must be a dictionary")
    
    # Check runFeedback
    if "runFeedback" not in data:
        raise ValidationError("final_feedback_json missing 'runFeedback' field")
    
    if not isinstance(data["runFeedback"], dict):
        raise ValidationError("final_feedback_json 'runFeedback' must be a dictionary")
    
    if "overallComment" not in data["runFeedback"]:
        raise ValidationError("final_feedback_json 'runFeedback' missing 'overallComment' field")
    
    overall_comment = data["runFeedback"]["overallComment"]
    if not isinstance(overall_comment, str) or not overall_comment.strip():
        raise ValidationError("final_feedback_json 'runFeedback.overallComment' must be a non-empty string")
    
    # Check perPart
    if "perPart" not in data:
        raise ValidationError("final_feedback_json missing 'perPart' field")
    
    if not isinstance(data["perPart"], dict):
        raise ValidationError("final_feedback_json 'perPart' must be a dictionary")
    
    # Validate each part
    required_criteria = ["fluency", "vocab", "grammar", "pronunciation"]
    
    for part_key, part_data in data["perPart"].items():
        # Validate part key is a string representing a part number or part-question_index (e.g., "1", "1-0", "1-1", "2-0", "3-0")
        if not isinstance(part_key, str):
            raise ValidationError(f"final_feedback_json 'perPart' keys must be strings, got {type(part_key).__name__}")
        
        # Accept either simple part numbers ("1", "2", "3") or composite keys ("1-0", "1-1", "2-0", "3-0", etc.)
        if "-" in part_key:
            # Composite key format: "part-question_index"
            parts = part_key.split("-")
            if len(parts) != 2:
                raise ValidationError(f"final_feedback_json 'perPart' composite key must be in format 'part-question_index', got '{part_key}'")
            part_num, q_idx = parts
            if part_num not in ["1", "2", "3"]:
                raise ValidationError(f"final_feedback_json 'perPart' composite key part number must be '1', '2', or '3', got '{part_num}' in '{part_key}'")
            try:
                int(q_idx)  # Validate question_index is a number
            except ValueError:
                raise ValidationError(f"final_feedback_json 'perPart' composite key question_index must be a number, got '{q_idx}' in '{part_key}'")
        else:
            # Simple part number format (backward compatibility)
            if part_key not in ["1", "2", "3"]:
                raise ValidationError(f"final_feedback_json 'perPart' key must be '1', '2', '3', or composite format like '1-0', got '{part_key}'")
        
        # Validate part_data structure
        if not isinstance(part_data, dict):
            raise ValidationError(f"final_feedback_json 'perPart.{part_key}' must be a dictionary")
        
        if "feedback" not in part_data:
            raise ValidationError(f"final_feedback_json 'perPart.{part_key}' missing 'feedback' field")
        
        if not isinstance(part_data["feedback"], dict):
            raise ValidationError(f"final_feedback_json 'perPart.{part_key}.feedback' must be a dictionary")
        
        # Validate all required criteria are present
        for criterion in required_criteria:
            if criterion not in part_data["feedback"]:
                raise ValidationError(f"final_feedback_json 'perPart.{part_key}.feedback' missing '{criterion}' field")
            
            feedback_text = part_data["feedback"][criterion]
            if not isinstance(feedback_text, str) or not feedback_text.strip():
                raise ValidationError(
                    f"final_feedback_json 'perPart.{part_key}.feedback.{criterion}' must be a non-empty string"
                )
    
    # Return cleaned dict (with stripped strings)
    cleaned = {
        "runFeedback": {
            "overallComment": data["runFeedback"]["overallComment"].strip()
        },
        "perPart": {}
    }
    
    for part_key, part_data in data["perPart"].items():
        cleaned["perPart"][part_key] = {
            "feedback": {
                criterion: part_data["feedback"][criterion].strip()
                for criterion in required_criteria
            }
        }
    
    return cleaned

