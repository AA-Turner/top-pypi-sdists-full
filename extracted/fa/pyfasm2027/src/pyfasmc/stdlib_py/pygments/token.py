"""Pure-FASM compiled `pygments.token` constants."""

from __future__ import annotations


class Token:
    """Hierarchical token type names compatible with `str(token)`."""

    Text = "Token.Text"
    Keyword = "Token.Keyword"
    Keyword_Constant = "Token.Keyword.Constant"
    Keyword_Type = "Token.Keyword.Type"
    Name = "Token.Name"
    Name_Function = "Token.Name.Function"
    Name_Class = "Token.Name.Class"
    Name_Builtin = "Token.Name.Builtin"
    Name_Tag = "Token.Name.Tag"
    Name_Attribute = "Token.Name.Attribute"
    String = "Token.String"
    Number = "Token.Number"
    Comment = "Token.Comment"
    Comment_Single = "Token.Comment.Single"
    Operator = "Token.Operator"
    Punctuation = "Token.Punctuation"
