import asyncio
import json
from app.services.mcq_generator import generate_mcqs_from_summary

async def evaluate_mcq_quality():
    """Evaluate the quality of generated MCQs"""
    test_summary = "• Machine learning is a subset of AI\n• It uses algorithms to learn from data\n• Supervised learning requires labeled data"
    
    mcqs = await generate_mcqs_from_summary(test_summary, 3, "medium")
    
    # Basic quality checks
    quality_score = 0
    total_checks = 0
    
    for mcq in mcqs:
        total_checks += 1
        if len(mcq['options']) == 4:  # Should have 4 options
            quality_score += 1
            
        total_checks += 1
        if mcq['answer'] in mcq['options']:  # Answer should be in options
            quality_score += 1
            
        total_checks += 1
        if len(mcq['question']) > 10:  # Question should be substantial
            quality_score += 1
    
    score_percentage = (quality_score / total_checks) * 100 if total_checks > 0 else 0
    
    print(f"MCQ Quality Evaluation:")
    print(f"Generated {len(mcqs)} MCQs")
    print(f"Quality Score: {score_percentage:.1f}%")
    
    # Regression gate: fail if score below 80%
    if score_percentage < 80:
        print("❌ REGRESSION: MCQ quality below threshold")
        return False
    else:
        print("✅ MCQ quality acceptable")
        return True

if __name__ == "__main__":
    result = asyncio.run(evaluate_mcq_quality())
    exit(0 if result else 1)