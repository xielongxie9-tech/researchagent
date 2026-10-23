# 结果质量判断输出类
class AnswerQuality():
    """
    评估最终回答质量的类
    """
    def __init__(self, correctness: float, completeness: float, citation : float, coherence: float, answer_score: float):
        self.correctness = correctness
        self.completeness = completeness
        self.citation = citation
        self.coherence = coherence
        self.answer_score = answer_score

