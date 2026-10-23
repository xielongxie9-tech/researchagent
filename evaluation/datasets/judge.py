from app.config.model import llm
from evaluation.datasets.dataset import EvaluationCase
from evaluation.datasets.schemas import JudgeEvaluation
from app.observabilty.usage import extract_usage
import re


class EvaluationJudge:
    def __init__(self):
        self.model = (
            llm.with_structured_output(
                JudgeEvaluation,
                include_raw=True,
            )
        )

    def build_prompt(self, case: EvaluationCase, answer : str) ->str:
        reference_points = "\n".join(f"{point}" for point in case.reference_points)
        citation_rule = (
            "引用是必须的" if case.citation_required else "引用1不是必须的"
        )
        return f"""
        你是一名严格的Research Agent评测专家，
        请根据用户问题，事实检查点和最终答案，
        对Research Agent 的输出结果进行评估。
        【用户问题：】
        {case.query}，
        【参考事实检查点：】
        {case.reference_points},
        【最终答案：】
        {answer}，
        【引用要求：】
        {citation_rule}。
        请从以下四个维度进行评分，每项1到10分：
        1. correctness_score : 
        判断答案中的检查点的事实是否和参考事实检查点一致。
        2. Relevance：
        判断是否直接回答了用户的问题。
        判断是否存在大量的无关内容。
        3. Completeness:
        判断答案是否覆盖参考事实检查点中的核心内容。
        4. Citation Coverage
        判断答案中的重要事实是否有明确的来源、
        引用或参考资料标识。
        
         注意：

        - 不要因为答案措辞不同而扣分。
        - 不能因为参考检查点没有提到某个事实，
          就直接认定该事实错误。
        - 如果答案包含无法从提供信息验证的明显事实，
          应降低 Correctness。
        - 如果没有任何引用，
          Citation 分数不能高。
        - 不要根据自己的常识替代参考事实检查点。
        - reasoning 只需要给出简洁、可审计的评分依据。
        -当前评测只能评价引用覆盖情况，
         不能验证 URL 或来源内容是否真的支持对应事实。
                """

    async def evaluate(self, case: EvaluationCase, answer: str):
        prompt = self.build_prompt(case, answer)
        result = await self.model.ainvoke(prompt)

        parsed = result.get("parsed")
        if not parsed:
            raise RuntimeError("LLM judge failed "
                               "produce structured output"
                               )
        raw = result.get("raw")
        if case.citation_required:
            if not self.has_citation_marker(answer):
                parsed.citation_coverage_score = 0

        usage = extract_usage(raw)
        return{
            "evaluation" : parsed,
            "input_tokens" : usage["input_tokens"],
            "output_tokens" : usage["output_tokens"],
            "total_tokens" : usage["total_tokens"],
        }

    # 获取评估agent的平均分，保留两位小数点
    @staticmethod
    def calculate_evaluation(
            evaluation: JudgeEvaluation,
    ) -> float:
        return round(
            (evaluation.correctness_score
             + evaluation.completeness_score
             + evaluation.citation_coverage_score
             +evaluation.relevance_score)/4,
            2,
        )

    # 模式匹配看是否answer中有引用来源
    @staticmethod
    def has_citation_marker(
            answer : str
    ) ->bool:

        patterns = [
         r"https?://\s+",
         r"\[\d+\]",
         r"\【\d+\】",
         r"来源[:；]",
         r"参考文献",
        ]
        return any(
            re.search(
                pattern,
                answer,
                re.IGNORECASE,
            )for pattern in patterns
        )

