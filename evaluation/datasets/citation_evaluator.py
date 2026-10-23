
class CitationEvaluator:
    def evaluate(self,
                 evidences: list,
                 answer: str):
        result = []

        for evidence in evidences:
            if evidence.url in answer:
              result.append(True)
            else:
                result.append(False)

        return{
            "citation_supported" : all(result)
        }