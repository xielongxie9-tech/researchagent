from app.config.model import llm
from evaluation.datasets.citation_schema import CitationVerification
from app.observabilty.usage import extract_usage


class CitationCorrectJudge:
    def __init__(self):
        self.model = llm.with_structured_output(
            CitationVerification,
            include_raw=True,
        )


    def build_prompt(self, claim: str, evidence):
        return f"""
        你是一名严格的科研引用验证专家。
        现在需要判断一个Citation是否真正的支持对应的Claim。
        
        【claim】: {claim}
        【evidence_title】 : {evidence.title}
        【evidence_source】 : {evidence.source}
        【evidence_content】 : {evidence.content}
        【evidence_url】 : {evidence.url}
        
        请判断：
        1. evidence是否直接支持claim。
        2. 如果只能部分支持一个降低score。
        3. 如果evidence和claim无关，supported应该设置为False。
        4. 不要使用evidence之外的消息证明claim。
        5. 不要因为文字表达不同而直接判定evidence不正常claim。
        
        评分标准：
        9-10分: evidence直接支持claim。
        7-8分: evidence基本支持claim,但是存在少量的信息缺失。
        4-6分: evidence只能部分支持claim。
        1-3分: evidence和claim的关联很弱。
        0分: evidence完全不能正常claim。 
        """

    async def verify(self, claim: str, evidence):
        prompt =  self.build_prompt(claim, evidence)
        result = await self.model.ainvoke(prompt)
        evaluation = result.get("parsed")
        if not evaluation:
            raise RuntimeError(
                "Citation judge failed to generated struct output"
            )
        raw = result.get("raw")
        usage = extract_usage(raw)
        return {
            "evaluation" : evaluation,
            "input_tokens" : usage.get("input_tokens"),
            "output_tokens" : usage.get("output_tokens"),
            "total_tokens" : usage.get("total_tokens"),
        }


