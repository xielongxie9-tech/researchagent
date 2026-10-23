import asyncio

import httpx


from app.config.setting import Settings, settings
from evaluation.citation_judge import CitationCorrectJudge
from evaluation.citation_mapper import map_citation_to_evidence, validate_citation_mapping
from evaluation.citation_parser import extract_citations
from evaluation.datasets.dataset import EvaluationCase
from evaluation.datasets.judge import EvaluationJudge
from evaluation.datasets.metrics import summarize_api_traces, summarize_evidence, hybrid_evidence_count
from evaluation.datasets.schemas import EvaluationCaseResult, JudgeEvaluation
from evaluation.citation_metrics import calculate_citation_correctness
from evaluation.evidence_loder import load_evidence
from app.schemas.common import Citation


class EvaluationRunner:

    def __init__(self,):

        self.base_url = (settings.EVALUATION_API_BASE_URL.rstrip("/"))
        self.client = (httpx.AsyncClient(timeout=30))
        self.judge = EvaluationJudge()
        self.citation_judge = CitationCorrectJudge()

    async def aclose(self):
        """异步关闭客户端"""
        if not self.client.is_closed:
            await self.client.aclose()

    async def close(self):
        """关闭客户端的别名（兼容之前的调用）"""
        await self.aclose()

    async def __aenter__(self):
        return self


    async def submit_research(
            self,
            case: EvaluationCase,
    ):
        response = await self.client.post(
            f"{self.base_url}"
            "/api/research",

            json={
                "query": case.query,
                "max_iterations":
                    case.max_iterations,
            },
        )

        response.raise_for_status()

        data = response.json()

        return data["research_id"]

    async def wait_for_completion(
            self,
            research_id: str,

        elapsed = 0,):

        while (
                elapsed
                < settings.EVALUATION_TIMEOUT
        ):

            response = await self.client.get(
                f"{self.base_url}"
                f"/api/research/"
                f"{research_id}"
            )

            response.raise_for_status()

            data = response.json()

            status = data["status"]

            if status in (
                    "COMPLETED",
                    "FAILED",
            ):
                return data

            await asyncio.sleep(
                settings.EVALUATION_POLL_INTERVAL
            )

            elapsed += (
                settings.EVALUATION_POLL_INTERVAL
            )

        raise TimeoutError(
            f"Research timed out: "
            f"{research_id}"
        )

    async def get_result(
            self,
            research_id: str,
    ):

        response = await self.client.get(
            f"{self.base_url}"
            f"/api/research/"
            f"{research_id}"
            "/result"
        )

        response.raise_for_status()

        return response.json()

    def extract_answer(
            self,
            result: dict,
    ) -> str:

        answer = result.get(
            "answer"
        )

        if answer:
            return answer

        final_report = result.get(
            "final_report"
        )

        if final_report:
            return final_report

        return ""

    async def get_traces(
            self,
            research_id: str,
    ):

        response = await self.client.get(
            f"{self.base_url}"
            f"/api/research/"
            f"{research_id}"
            "/traces"
        )

        response.raise_for_status()

        data = response.json()

        return data.get(
            "traces",
            []
        )

    def evaluate_answer(
            self,
            case: EvaluationCase,
            answer: str,
    ):

        answer_length = len(
            answer
        )

        matched_keywords = 0

        answer_lower = (
            answer.lower()
        )

        for keyword in (
                case.expected_keywords
        ):

            if (
                    keyword.lower()
                    in answer_lower
            ):
                matched_keywords += 1

        if case.expected_keywords:

            keyword_score = (
                    matched_keywords
                    / len(
                case.expected_keywords
            )
            )

        else:

            keyword_score = 1.0

        quality_passed = (
                answer_length
                >= case.min_answer_length
                and keyword_score
                >= 0.6
        )

        return (
            answer_length,
            keyword_score,
            quality_passed,
        )

    async def run_case(
            self,
            case: EvaluationCase,
    ):

        try:
            research_id = await self.submit_research(case)
            status = await self.wait_for_completion(research_id)
            result = await self.get_result(research_id)
            retrieval_metrics = result.get("retrieval_metrics", [])
            answer = self.extract_answer(result)
            evidences_data = result.get("evidences", [])
            evidences = load_evidence(evidences_data)
            vector_retrieval_count = sum(
                item.get("vector_count", 0) for item in retrieval_metrics
            )
            web_retrieval_count = sum(
                item.get("web_count", 0) for item in retrieval_metrics
            )
            fused_retrieval_count = sum(
                item.get("fused_count", 0) for item in retrieval_metrics
            )
            reranked_retrieval_count = sum(
                item.get("reranked_count", 0) for item in retrieval_metrics
            )
            evidence_metrics = (
                summarize_evidence(
                    evidences
                )
            )
            hybrid_count = hybrid_evidence_count(evidences)
            citation_results = await self.evaluate_citations(answer, evidences)
            await self.save_evaluation(research_id, citation_results)
            traces = await self.get_traces(research_id)
            metrics = summarize_api_traces(traces)
            (
                answer_length,
                keyword_score,
                quality_passed,
            ) = self.evaluate_answer(case, answer,)
            judge_result = self.judge.evaluate(case, answer)
            judge_evaluation = judge_result["evaluation"]
            judge_overall_score = self.judge.calculate_evaluation(judge_evaluation)
            judge_is_passed = (self.judge_passed(judge_evaluation,judge_overall_score))

            return EvaluationCaseResult(
                case_id=case.case_id,
                query=case.query,
                research_id=research_id,
                status=status["status"],
                answer=answer,
                answer_length=answer_length,
                keyword_score=keyword_score,
                quality_passed=quality_passed,
                llm_calls=metrics["llm_calls"],
                tool_calls=metrics["tool_calls"],
                node_calls=metrics["node_calls"],
                input_tokens=metrics["input_tokens"],
                output_tokens=metrics["output_tokens"],
                total_tokens=metrics["total_tokens"],
                tool_retries=metrics["tool_retries"],
                llm_latency_ms=metrics["llm_latency_ms"],
                tool_latency_ms=metrics["tool_latency_ms"],
                node_latency_ms=metrics["node_latency_ms"],
                correctness_score=judge_evaluation["correctness_score"],
                relevance_score=judge_evaluation["relevance_score"],
                completeness_score=judge_evaluation["completeness_score"],
                citation_score=judge_evaluation["citation_score"],
                judge_overall_score=judge_overall_score,
                judge_passed=judge_is_passed,
                judge_input_tokens=judge_result["judge_input_tokens"],
                judge_output_tokens=judge_result["judge_output_tokens"],
                judge_total_tokens=judge_result["judge_total_tokens"],
                citation_correctness_score=citation_results["score"],
                citation_supported_count=citation_results["supported_count"],
                citation_correctness_rate=citation_results["correctness_rate"],
                citation_count=citation_results["count"],
                citation_judge_tokens=citation_results["judge_tokens"],
                evidence_count=(
                    evidence_metrics[
                        "evidence_count"
                    ]
                ),

                average_retrieval_score=(
                    evidence_metrics[
                        "average_retrieval_score"
                    ]
                ),

                domain_count=(
                    evidence_metrics[
                        "domain_count"
                    ]
                ),
                hybrid_evidence_count=hybrid_count,
                vector_retrieval_count=vector_retrieval_count,
                web_retrieval_count=web_retrieval_count,
                fused_retrieval_count=fused_retrieval_count,
                reranked_evidence_count=reranked_retrieval_count,
            )
        except Exception as e:

            return EvaluationCaseResult(
                case_id=case.case_id,
                query=case.query,
                research_id=None,
                status="FAILED",
                answer=None,
                answer_length=0,
                keyword_score=0.0,
                quality_passed=False,
                llm_calls=0,
                tool_calls=0,
                node_calls=0,
                input_tokens=0,
                output_tokens=0,
                total_tokens=0,
                tool_retries=0,
                llm_latency_ms=0,
                tool_latency_ms=0,
                node_latency_ms=0,
                error=str(e),
                correctness_score=0.0,
                relevance_score=0.0,
                completeness_score=0.0,
                citation_score=0.0,
                judge_overall_score=0.0,
                judge_passed=False,
                judge_input_tokens=0,
                judge_output_tokens=0,
                judge_total_tokens=0,
                citation_correctness_score=0.0,
                citation_correctness_rate=0.0,
                citation_supported_count=0,
                citation_count=0,
                citation_judge_tokens=0,
                evidence_count=0,

                average_retrieval_score=0.0,

                domain_count=0,
            )

    def judge_passed(self, evaluation:JudgeEvaluation, over_all_score: float) ->bool:
        return (
                over_all_score >= 7.0
                and evaluation.correctness_score >=6.0
                and evaluation.completeness_score >= 6.0
        )
    async def run_dataset(
            self,
            dataset: list[
                EvaluationCase
            ],
    ):

        results = []

        for case in dataset:
            print(
                "\n"
                + "=" * 60
            )

            print(
                f"Evaluation Case: "
                f"{case.case_id}"
            )

            print(
                f"Query: {case.query}"
            )

            result = await self.run_case(
                case
            )

            results.append(
                result
            )

            print(
                f"Status: "
                f"{result.status}"
            )

            print(
                f"LLM Calls: "
                f"{result.llm_calls}"
            )

            print(
                f"Tool Calls: "
                f"{result.tool_calls}"
            )

            print(
                f"Total Tokens: "
                f"{result.total_tokens}"
            )

            print(
                f"Keyword Score: "
                f"{result.keyword_score:.2%}"
            )

            print(
                f"Correctness: "
                f"{result.correctness_score:.2f}"
            )

            print(
                f"Relevance: "
                f"{result.relevance_score:.2f}"
            )

            print(
                f"Completeness: "
                f"{result.completeness_score:.2f}"
            )

            print(
                f"Citation: "
                f"{result.citation_score:.2f}"
            )

            print(
                f"Judge Overall: "
                f"{result.judge_overall_score:.2f}"
            )

            print(
                f"Judge Passed: "
                f"{result.judge_passed}"
            )

        return results
    async def evaluate_citations(self, answer: str, evidences):
        """
            完成：
            Answer
            ↓
            Citation Parsing
            ↓
            Evidence Mapping
            ↓
            Semantic Verification
            """
        citations = extract_citations(answer)
        mapped_citations = map_citation_to_evidence(citations, evidences)
        mapping_valid = validate_citation_mapping(mapped_citations)
        if not mapped_citations:
            return {
                "score": 0.0,
                "correctness_score" : 0.0,
                "supported_count" : 0,
                "citation_count" : 0,
                "judge_total_tokens" : 0,
            }
        verification_results = []
        judge_total_tokens = 0
        for mapped_citation in mapped_citations:
            if not mapped_citation["mapped_valid"]:
                verification_results.append({
                    "citation_index" : mapped_citation["index"],
                    "evidence_id" : None,
                    "claim" : mapped_citation["claim"],
                    "supported" : False,
                    "score" : 0.0,
                    "reson" : "Citation does not map to an Evidence",
                })
                continue
            judge_rsult = await self.citation_judge.verify(mapped_citation["claim"], mapped_citation["evidence"])
            evaluation = judge_rsult["evaluation"]
            judge_total_tokens += judge_rsult["total_tokens"]
            verification_results.append({
                "citation_index" : mapped_citation["index"],
                "evidence_id" : mapped_citation["evidence_id"] if mapped_citation["mapped_valid"] else None,
                "claim" : mapped_citation.claim,
                "supported" : evaluation.supported,
                "score" : evaluation.score,
                "reson" : evaluation.reson,
            })
        metrics = calculate_citation_correctness(verification_results)
        return {
            **metrics,
            "mapping_valid" : mapping_valid,
            "verification_results" : verification_results,
            "judge_total_tokens" : judge_total_tokens,
        }

async def save_evaluation(
    self,
    research_id: str,
    citation_result: dict,
):

    response = await self.client.post(

        f"{self.base_url}"
        f"/api/research/"
        f"{research_id}"
        "/evaluation",

        json={
            "verification_results":
                citation_result[
                    "verification_results"
                ]
        },
    )

    response.raise_for_status()

    return response.json()