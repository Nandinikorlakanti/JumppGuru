import pytest
from unittest.mock import AsyncMock, patch
from app.services.mcq_generator import generate_mcqs_from_summary

@pytest.mark.asyncio
async def test_generate_mcqs_from_summary():
    summary = "• Python is a programming language\n• It is used for web development"
    
    mock_response = {
        "choices": [
            {
                "message": {
                    "content": '''[
                        {
                            "question": "What is Python?",
                            "options": ["A programming language", "A snake", "A tool", "A game"],
                            "answer": "A programming language",
                            "explanation": "Python is a high-level programming language."
                        }
                    ]'''
                }
            }
        ]
    }
    
    with patch('app.services.mcq_generator.client.chat.completions.create', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response
        
        mcqs = await generate_mcqs_from_summary(summary, 1, "medium")
        
        assert len(mcqs) == 1
        assert mcqs[0]["question"] == "What is Python?"
        assert mcqs[0]["answer"] == "A programming language"