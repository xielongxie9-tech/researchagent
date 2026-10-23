import logging

from app.observabilty.context import get_research_id


# 调用resaerchlogger保存所有的日志
# 对应loggeradapter在每次log的时候都会输出其中的内容
class ResearchLoggerAdapter(logging.LoggerAdapter):
    def process(self, msg, kwargs):
        research_id = get_research_id()
        if research_id is not None:
            msg = (
                f"research_id: {research_id} "
                f"{msg}"
            )
        return msg, kwargs

# 获取researchlogger对象
def get_logger(name: str) -> ResearchLoggerAdapter:
    logger = logging.getLogger(name)
    return ResearchLoggerAdapter(logger,{})
