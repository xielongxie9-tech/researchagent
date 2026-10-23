# 给不同的源继续评级
from app.config.constants import SOURCE_PRIORITY


def source_priority(source_type):
    return SOURCE_PRIORITY.get(source_type, 0)