# # 注册字体（如有中文或特殊字符）
# try:
#     font_dir = '/app/workflow/api/fonts/dejavu-fonts-ttf-2.37/ttf/'
#     font_path = os.path.join(font_dir, 'DejaVuSans.ttf')
#     font_bold_path = os.path.join(font_dir, 'DejaVuSans-Bold.ttf')
#     if os.path.exists(font_path):
#         pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))
#     if os.path.exists(font_bold_path):
#         pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', font_bold_path))
#     default_font = 'DejaVuSans'
# except Exception:
#     default_font = 'Helvetica'

from adp_operator.core.llm_serving import LLMServingABC


__all__ = ["LLMServingABC"]
