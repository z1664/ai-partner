import logging
from logging.handlers import RotatingFileHandler
import os

def setup_logger():
    logger = logging.getLogger("ai_partner")
    logger.setLevel(logging.INFO)
    #防止多次导入，重复添加handler造成日志重复打印
    if logger.handlers:
        return logger

    #日志格式
    log_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] | %(name)s | %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S"
    )

    #文件处理器：滚动日志
    file_handler = RotatingFileHandler(
        filename = "rag_log.log",
        maxBytes = 1024 * 1024 * 5, #5MB
        backupCount = 3,  #备份3个
        encoding = "utf-8"
    )
    file_handler.setFormatter(log_formatter)

    #控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger

#全局单列logger，其他文件直接导入使用
logger = setup_logger()