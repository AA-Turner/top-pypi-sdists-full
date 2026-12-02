import re
import os

def extract_filename_from_path(file_path: str) -> str:
    """
    从文件路径中提取不带路径和扩展名的文件名

    Args:
        file_path: 文件路径，例如 "documents/file1.pdf" 或 "/tmp/dataset_123_file1.pdf"

    Returns:
        不带路径和扩展名的文件名，例如 "file1"
    """
    # 获取基础文件名（去掉路径）
    basename = os.path.basename(file_path)
    # 去掉扩展名
    filename_without_ext = os.path.splitext(basename)[0]
    return filename_without_ext


def simplify_filename(filename: str) -> str:
    """
    精简文件名，去除常见的前缀多余部分

    例如:
    - "dataset_cc593afc-0398-4cbf-a1a7-9c413b25977e_lh-test-英文翻译pdf" -> "lh-test-英文翻译pdf"
    - "file_abc123_myfile" -> "myfile"
    - "lh-test-英文翻译pdf" -> "lh-test-英文翻译pdf" (无前缀则保持原样)

    Args:
        filename: 原始文件名

    Returns:
        精简后的文件名
    """
    if not filename:
        return filename

    # 匹配常见的前缀模式:
    # - dataset_<uuid>_
    # - file_<id>_
    # - <任意前缀>_<uuid>_
    # UUID 格式: 8-4-4-4-12 个十六进制字符，用连字符分隔
    # 模式1: 匹配 dataset_<uuid>_ 或 file_<uuid>_ 等前缀
    pattern1 = r'^(?:dataset|file|data|doc|document)_[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}_(.+)$'
    match = re.match(pattern1, filename, re.IGNORECASE)
    if match:
        return match.group(1)

    # 模式2: 匹配任意前缀_<uuid>_
    pattern2 = r'^.+_[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}_(.+)$'
    match = re.match(pattern2, filename, re.IGNORECASE)
    if match:
        return match.group(1)

    # 如果没有匹配到模式，返回原文件名
    return filename
