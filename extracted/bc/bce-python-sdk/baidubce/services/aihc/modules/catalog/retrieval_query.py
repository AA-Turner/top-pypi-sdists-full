# -*- coding: utf-8 -*-
# Copyright (c) 2026 Baidu.com, Inc. All Rights Reserved
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file
# except in compliance with the License. You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed under the
# License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions
# and limitations under the License.

"""AIHC 数据湖检索的只读查询、列表达式与查询结果。"""
from __future__ import absolute_import

import copy
import datetime
import json
import math
import re
import time
import warnings

from baidubce import compat
from baidubce import utils
from baidubce.bce_response import BceResponse
from baidubce.exception import BceClientError
from baidubce.services.aihc.modules.catalog.catalog_model import RetrievalExportFormat
from baidubce.services.aihc.modules.catalog.catalog_model import RetrievalQueryState
from baidubce.services.aihc.modules.catalog.catalog_model import build_body

_PAGE_SIZES = (10, 20, 50, 100)
_TABLE_PART_RE = re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,63}\Z')
_RESERVED_CATALOGS = frozenset([
    'internal', 'information_schema', 'mysql', 'lake', 'lance_bos', 'lance_pfs',
])
_clock = getattr(time, 'monotonic', time.time)


def _text(value):
    """将字符串统一转为文本类型，避免 Python 2.7 混用字节串和 unicode 触发解码异常。"""
    return compat.convert_to_unicode(value)


def _integer(value, minimum):
    """校验整数下界，排除布尔值。"""
    if isinstance(value, bool) or not isinstance(value, compat.integer_types):
        raise TypeError('Expected an integer')
    if value < minimum:
        raise ValueError('Expected an integer >= %d' % minimum)
    return value


def _name(value):
    """校验列名或别名。"""
    if not isinstance(value, compat.string_types):
        raise TypeError('Expected a string identifier')
    value = _text(value)
    if not value.strip() or u'\x00' in value:
        raise ValueError('Invalid identifier')
    return value


def _quote(name):
    """按单段标识符转义反引号。"""
    return u'`%s`' % _name(name).replace(u'`', u'``')


def _table_sql(table):
    """校验三段限定表名（对齐引擎目录名约束），统一为逐段反引号引用。"""
    if not isinstance(table, compat.string_types):
        raise ValueError('Expected catalog.database.table')
    table = _text(table)
    parts = table.split(u'.')
    if len(parts) != 3:
        raise ValueError('Expected catalog.database.table')
    names = []
    for idx, part in enumerate(parts):
        if re.match(r'^`(?:[^`]|``)+`\Z', part):
            part = part[1:-1].replace(u'``', u'`')
        if not _TABLE_PART_RE.match(part):
            raise ValueError('Invalid table identifier: %s' % part)
        if idx == 0 and part.lower() in _RESERVED_CATALOGS:
            raise ValueError('Reserved catalog name is not allowed: %s' % part)
        names.append(_quote(part))
    return u'.'.join(names)


def _number(value):
    """将有限数值转换为 SQL 数字。"""
    if isinstance(value, bool) or not isinstance(value, compat.integer_types + (float,)):
        raise TypeError('Expected a number')
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        raise ValueError('Expected a finite number')
    return _text(repr(float(value))) if isinstance(value, float) else u'%d' % value


def _vector(values, separator):
    """校验非空向量并生成数组字面量。"""
    if not isinstance(values, (list, tuple)):
        raise TypeError('Expected a list or tuple')
    if not values:
        raise ValueError('Expected a non-empty vector')
    return u'[%s]' % _text(separator).join(_number(v) for v in values)


def _literal(value, prefilter=False):
    """转义 SQL 字面量；预过滤模式遵循 Lance SQL 规则并拒绝不兼容的反斜杠。"""
    if value is None:
        return u'NULL'
    if isinstance(value, bool):
        return u'TRUE' if value else u'FALSE'
    if isinstance(value, compat.string_types):
        value = _text(value)
        if prefilter:
            if u'\\' in value or u'\x00' in value:
                raise ValueError(
                    'Backslashes and NUL bytes are not supported in TVF prefilter; use .filter() instead')
            return u"'%s'" % value.replace(u"'", u"''")
        return u"'%s'" % value.replace(u'\\', u'\\\\').replace(u"'", u"''").replace(u'\x00', u'\\0')
    return _number(value)


def _render(value, params, prefilter=False):
    """按 SQL 出现顺序绑定标量，params 为 None 时直接内联。"""
    if isinstance(value, Expr):
        return value._sql(params, prefilter=prefilter)
    if isinstance(value, datetime.datetime):
        value = _text(value.isoformat(' '))
    elif isinstance(value, datetime.date):
        value = _text(value.isoformat())
    if params is None:
        return _literal(value, prefilter=prefilter)
    if value is not None and not isinstance(value, compat.string_types + (bool,)):
        _number(value)
    elif isinstance(value, compat.string_types):
        value = _text(value)
    params.append(value)
    return u'?'


def _require_expr(value):
    """要求显式的列或谓词表达式。"""
    if not isinstance(value, Expr):
        raise TypeError('Expected an expression')
    return value


def _require_non_alias(value):
    """禁止在投影外复用带 AS 别名的表达式。"""
    value = _require_expr(value)
    if isinstance(value, AliasedExpr):
        raise ValueError(
            "Aliased expression cannot be used outside select()/agg(); "
            "use col('%s') or the unaliased expression" % value._alias_name)
    return value


def _as_expr(value, allow_alias=True):
    """将字符串列名转换为列表达式。"""
    if isinstance(value, compat.string_types):
        return col(value)
    return _require_expr(value) if allow_alias else _require_non_alias(value)


def _escape_like(value):
    """转义 LIKE 模式中的通配符和转义符。"""
    if not isinstance(value, compat.string_types):
        raise TypeError('Expected a string')
    value = _text(value)
    return value.replace(u'\\', u'\\\\').replace(u'%', u'\\%').replace(u'_', u'\\_')


class Expr(object):
    """延迟编译的 SQL 表达式，使用 &、| 和 ~ 组合条件。"""

    def __init__(self, template, *args, **kwargs):
        """保存内部 SQL 模板及其子表达式或标量参数。"""
        self._template = _text(template)
        self._args = args
        self._has_agg = bool(kwargs.get('is_agg', False)) or any(
            isinstance(arg, Expr) and arg._has_agg for arg in args)
        self._has_vector_dist = bool(kwargs.get('is_vector_dist', False)) or any(
            isinstance(arg, Expr) and arg._has_vector_dist for arg in args)

    def _sql(self, params, prefilter=False):
        """递归编译子表达式，不对标识符或用户数据做二次格式化。"""
        if not self._args:
            return self._template
        return self._template % tuple(_render(arg, params, prefilter=prefilter) for arg in self._args)

    def _check_operand(self, other):
        """检查二元操作数，确保不将带别名的表达式拼进子表达式。"""
        _require_non_alias(self)
        if isinstance(other, Expr):
            _require_non_alias(other)
        return other

    def __bool__(self):
        """禁止 Python 提前求值或短路。"""
        raise TypeError('Use &, | and ~ to combine expressions')

    __nonzero__ = __bool__

    def __eq__(self, other):
        """判断相等或为空。"""
        if other is None:
            return self.is_null()
        return Expr(u'(%s = %s)', self, self._check_operand(other))

    def __ne__(self, other):
        """判断不等或非空。"""
        if other is None:
            return self.is_not_null()
        return Expr(u'(%s != %s)', self, self._check_operand(other))

    def __lt__(self, other):
        """判断小于。"""
        return Expr(u'(%s < %s)', self, self._check_operand(other))

    def __le__(self, other):
        """判断小于等于。"""
        return Expr(u'(%s <= %s)', self, self._check_operand(other))

    def __gt__(self, other):
        """判断大于。"""
        return Expr(u'(%s > %s)', self, self._check_operand(other))

    def __ge__(self, other):
        """判断大于等于。"""
        return Expr(u'(%s >= %s)', self, self._check_operand(other))

    def __and__(self, other):
        """组合同时满足的条件。"""
        return Expr(u'(%s AND %s)', _require_non_alias(self), _require_non_alias(other))

    def __or__(self, other):
        """组合至少满足其一的条件。"""
        return Expr(u'(%s OR %s)', _require_non_alias(self), _require_non_alias(other))

    def __invert__(self):
        """对条件取反。"""
        return Expr(u'(NOT %s)', _require_non_alias(self))

    def is_null(self):
        """判断是否为空。"""
        return Expr(u'(%s IS NULL)', _require_non_alias(self))

    def is_not_null(self):
        """判断是否非空。"""
        return Expr(u'(%s IS NOT NULL)', _require_non_alias(self))

    def _membership(self, values, negate):
        """展开集合为独立参数，空集合用常量条件表示。"""
        _require_non_alias(self)
        if isinstance(values, compat.string_types + (compat.binary_type,)):
            raise TypeError('Expected a collection of scalar values')
        values = tuple(values)
        if not values:
            return Expr(u'(1 = 1)' if negate else u'(1 = 0)')
        if any(isinstance(v, Expr) for v in values):
            raise TypeError('Expected scalar values')
        op = u'NOT IN' if negate else u'IN'
        return Expr(u'(%%s %s (%s))' % (op, u', '.join([u'%s'] * len(values))), self, *values)

    def isin(self, values):
        """判断值是否属于集合。"""
        return self._membership(values, False)

    def not_isin(self, values):
        """判断值是否不属于集合。"""
        return self._membership(values, True)

    def between(self, low, high):
        """判断值是否位于闭区间内。"""
        return Expr(u'(%s BETWEEN %s AND %s)', self, self._check_operand(low), self._check_operand(high))

    def like(self, pattern):
        """匹配 LIKE 模式。"""
        return Expr(u'(%s LIKE %s)', self, self._check_operand(pattern))

    def not_like(self, pattern):
        """排除匹配 LIKE 模式的值。"""
        return Expr(u'(%s NOT LIKE %s)', self, self._check_operand(pattern))

    def contains(self, substr):
        """判断是否包含指定子串。"""
        return self.like(u'%' + _escape_like(substr) + u'%')

    def startswith(self, prefix):
        """判断是否以指定前缀开始。"""
        return self.like(_escape_like(prefix) + u'%')

    def endswith(self, suffix):
        """判断是否以指定后缀结束。"""
        return self.like(u'%' + _escape_like(suffix))

    def alias(self, name):
        """设置投影别名，仅允许在 select()/agg() 投影位置使用。"""
        return AliasedExpr(_require_non_alias(self), name)

    def asc(self):
        """生成升序排序项。"""
        return OrderExpr(_require_non_alias(self), u'ASC')

    def desc(self):
        """生成降序排序项。"""
        return OrderExpr(_require_non_alias(self), u'DESC')

    def count(self):
        """统计非空值个数。"""
        return Expr(u'COUNT(%s)', _require_non_alias(self), is_agg=True)

    def count_distinct(self):
        """统计不同非空值的个数。"""
        return Expr(u'COUNT(DISTINCT %s)', _require_non_alias(self), is_agg=True)

    def sum(self):
        """计算总和。"""
        return Expr(u'SUM(%s)', _require_non_alias(self), is_agg=True)

    def avg(self):
        """计算平均值。"""
        return Expr(u'AVG(%s)', _require_non_alias(self), is_agg=True)

    def min(self):
        """计算最小值。"""
        return Expr(u'MIN(%s)', _require_non_alias(self), is_agg=True)

    def max(self):
        """计算最大值。"""
        return Expr(u'MAX(%s)', _require_non_alias(self), is_agg=True)

    def cosine_distance(self, vector):
        """计算与目标向量的余弦距离。"""
        return Expr(
            u'cosine_distance(%%s, %s)' % _vector(vector, u', '),
            _require_non_alias(self), is_vector_dist=True)

    def l2_distance(self, vector):
        """计算与目标向量的欧氏距离。"""
        return Expr(
            u'l2_distance(%%s, %s)' % _vector(vector, u', '),
            _require_non_alias(self), is_vector_dist=True)

    def inner_product(self, vector):
        """计算与目标向量的内积。"""
        return Expr(
            u'inner_product(%%s, %s)' % _vector(vector, u', '),
            _require_non_alias(self), is_vector_dist=True)


class AliasedExpr(Expr):
    """带投影别名的表达式，仅可在 select()/agg() 中使用。"""

    def __init__(self, expr, name):
        """保存目标别名并构造带 AS 的投影表达式。"""
        self._alias_name = _name(name)
        super(AliasedExpr, self).__init__(u'%s AS %s', expr, Column(self._alias_name))


class Column(Expr):
    """按原始列名引用的单列。"""

    def __init__(self, name):
        """引用一段列名，保留其中的点和反引号。"""
        super(Column, self).__init__(_quote(name))


class OrderExpr(object):
    """排序表达式及方向。"""

    def __init__(self, expr, direction):
        """保存排序项。"""
        self.expr = _require_non_alias(expr)
        self.direction = _text(direction)


def col(name):
    """通过列名创建表达式。"""
    return Column(name)


class Functions(object):
    """接收列名或表达式的聚合函数。"""

    @staticmethod
    def count(expr=None):
        """统计行数，指定列时仅统计非空值。"""
        return Expr(u'COUNT(*)', is_agg=True) if expr is None else _as_expr(expr, allow_alias=False).count()

    @staticmethod
    def count_distinct(expr):
        """统计去重后的非空值个数。"""
        return _as_expr(expr, allow_alias=False).count_distinct()

    @staticmethod
    def sum(expr):
        """计算总和。"""
        return _as_expr(expr, allow_alias=False).sum()

    @staticmethod
    def avg(expr):
        """计算平均值。"""
        return _as_expr(expr, allow_alias=False).avg()

    @staticmethod
    def min(expr):
        """计算最小值。"""
        return _as_expr(expr, allow_alias=False).min()

    @staticmethod
    def max(expr):
        """计算最大值。"""
        return _as_expr(expr, allow_alias=False).max()


func = Functions()


def _property(value):
    """将表值函数属性编码为双引号字符串，保留内层 SQL 的转义。"""
    if isinstance(value, bool):
        value = u'true' if value else u'false'
    elif isinstance(value, compat.string_types):
        value = _text(value)
    else:
        value = _number(value)
    # 服务端扫描占位符时按引号配对，双写引号可避免外层的 ? 被当作字符串。
    return u'"%s"' % value.replace(u'\\', u'\\\\').replace(u'"', u'""').replace(u'\x00', u'\\0')


def _render_prefilter(expr):
    """将表值函数预过滤表达式编译为 Lance/Doris 双侧一致的标量过滤条件。"""
    expr = _require_non_alias(expr)
    if expr._has_agg or expr._has_vector_dist:
        raise ValueError('TVF prefilter only supports scalar column predicates')
    return expr._sql(None, prefilter=True)


def _field(obj, key, default=None):
    """兼容原始 JSON 字段和 SDK 转换后的下划线属性。"""
    data = obj if isinstance(obj, dict) else vars(obj)
    if key in data:
        return data[key]
    return data.get(utils.pythonize_name(key), default)


class RetrievalQuery(object):
    """只读、延迟执行的单表检索查询。链式操作返回独立查询。"""

    def __init__(self, client, engine_id, table=None, table_id=None, version=None, config=None):
        """保存数据源和请求配置，按版本共享表描述缓存。"""
        if table is None and table_id is None:
            raise ValueError('Either table or table_id must be provided')
        self._client = client
        self._engine_id = engine_id
        self._table = _text(table) if table is not None else None
        self._source = _table_sql(table) if table is not None else None
        self._table_id = table_id
        self._version = _integer(version, 1) if version is not None else None
        self._config = config
        self._schemas = {}
        self._select = ()
        self._distinct = False
        self._where = None
        self._group = ()
        self._having = None
        self._order = ()
        self._limit = None
        self._offset = None
        self._tvf = None

    def _copy(self, **changes):
        """浅拷贝查询，仅替换本次操作涉及的不可变子句。"""
        query = copy.copy(self)
        query.__dict__.update(changes)
        return query

    def select(self, *cols):
        """按列名或表达式指定投影列。"""
        if not cols:
            raise ValueError('select requires at least one column')
        return self._copy(_select=tuple(_as_expr(c, allow_alias=True) for c in cols))

    def distinct(self):
        """对投影结果去重。"""
        return self._copy(_distinct=True)

    def filter(self, expr):
        """添加筛选条件，多次调用按 AND 合并。"""
        expr = _require_non_alias(expr)
        return self._copy(_where=expr if self._where is None else self._where & expr)

    where = filter

    def group_by(self, *cols):
        """指定分组列或分组表达式。"""
        return self._copy(_group=tuple(_as_expr(c, allow_alias=False) for c in cols))

    def agg(self, *exprs):
        """依次投影分组列与聚合表达式，保留首次出现的投影项。"""
        if not exprs:
            raise ValueError('agg requires at least one expression')
        projection = []
        seen = set()
        for expr in self._group + exprs:
            key = _require_expr(expr)._sql(None)
            if key not in seen:
                projection.append(expr)
                seen.add(key)
        return self._copy(_select=tuple(projection))

    def having(self, expr):
        """添加聚合后的筛选条件，多次调用按 AND 合并。"""
        expr = _require_non_alias(expr)
        return self._copy(_having=expr if self._having is None else self._having & expr)

    def order_by(self, *items):
        """指定排序项，未指定方向时按升序排序。"""
        order = tuple(
            i if isinstance(i, OrderExpr) else _as_expr(i, allow_alias=False).asc() for i in items)
        return self._copy(_order=order)

    def limit(self, n):
        """设置最多返回的行数。"""
        return self._copy(_limit=_integer(n, 0))

    def offset(self, n):
        """设置跳过的行数，须与 limit() 配合使用。"""
        return self._copy(_offset=_integer(n, 0))

    def version(self, ver):
        """指定查询的物理 Lance 表版本（生成 FOR VERSION AS OF / TVF version 与 versionPins）。

        LeRobot 逻辑版本请通过 ``execute_retrieval_query(..., version_pins=...)`` 指定；
        传入 None 清除版本限制。
        """
        return self._copy(_version=_integer(ver, 1) if ver is not None else None)

    def _search(self, function, column, prefilter, options):
        """保存检索属性，表名和版本留到编译时解析。"""
        if self._tvf is not None:
            raise ValueError('Only one search function is allowed per query')
        properties = [('column', _name(column))]
        properties.extend(options)
        if prefilter is not None:
            properties.extend([('prefilter', True), ('filter', _render_prefilter(prefilter))])
        args = u', '.join(u'"%s" = %s' % (k, _property(v)) for k, v in properties if v is not None)
        return self._copy(_tvf=(function, args))

    def vector_search(self, column, query_vector, top_k=10, metric='cosine', nprobes=None,
                      prefilter=None, refine_factor=None, ef=None, distance_lower_bound=None,
                      distance_upper_bound=None, use_index=None, offset=None):
        """按向量相似度召回，可通过 prefilter 在检索前过滤。

        Args:
            column: 向量列名
            query_vector: 非空有限实数列表或元组
            top_k: 召回条数，正整数
            metric: 距离度量
            nprobes: 探测分区数，正整数
            prefilter: 检索前的标量过滤表达式（不支持含反斜杠或 NUL 字符的字面量）
            refine_factor: 精排倍数，正整数
            ef: 搜索候选集大小，正整数
            distance_lower_bound: 距离下界
            distance_upper_bound: 距离上界
            use_index: 是否使用索引（bool）
            offset: 检索结果偏移量，非负整数
        """
        top_k = _integer(top_k, 1)
        metric = _name(metric)
        if nprobes is not None:
            nprobes = _integer(nprobes, 1)
        if refine_factor is not None:
            refine_factor = _integer(refine_factor, 1)
        if ef is not None:
            ef = _integer(ef, 1)
        if distance_lower_bound is not None:
            _number(distance_lower_bound)
        if distance_upper_bound is not None:
            _number(distance_upper_bound)
        if use_index is not None and not isinstance(use_index, bool):
            raise TypeError('use_index must be a bool')
        if offset is not None:
            offset = _integer(offset, 0)
        return self._search('vector_search', column, prefilter, [
            ('query_vector', _vector(query_vector, u',')), ('top_k', top_k), ('metric', metric),
            ('nprobes', nprobes), ('refine_factor', refine_factor), ('ef', ef),
            ('distance_lower_bound', distance_lower_bound), ('distance_upper_bound', distance_upper_bound),
            ('use_index', use_index), ('offset', offset),
        ])

    def full_text_search(self, column, query, top_k=10, prefilter=None, operator=None,
                         query_type=None, coverage_mode=None, max_fuzzy_distance=None, slop=None, offset=None):
        """按全文索引召回，可指定匹配方式与预过滤表达式。

        Args:
            column: 全文索引列名
            query: 非空检索文本
            top_k: 召回条数，正整数
            prefilter: 检索前的标量过滤表达式（不支持含反斜杠或 NUL 字符的字面量）
            operator: 关键词组合操作符（phrase 查询不支持）
            query_type: 查询类型
            coverage_mode: 索引覆盖模式
            max_fuzzy_distance: 模糊匹配的最大编辑距离（当前仅支持 0 或省略）
            slop: 短语匹配允许的词间距（match 查询不支持）
            offset: 检索结果偏移量，非负整数
        """
        query = _name(query)
        top_k = _integer(top_k, 1)
        if operator is not None:
            operator = _name(operator)
        if query_type is not None:
            query_type = _name(query_type)
        if coverage_mode is not None:
            coverage_mode = _name(coverage_mode)
        if max_fuzzy_distance is not None:
            max_fuzzy_distance = _integer(max_fuzzy_distance, 0)
            if max_fuzzy_distance > 0:
                raise ValueError('max_fuzzy_distance > 0 is not supported by Doris full_text_search')
        if slop is not None:
            slop = _integer(slop, 0)
        if offset is not None:
            offset = _integer(offset, 0)
        qtype = (query_type or u'match').strip().lower()
        if qtype == u'match' and slop is not None:
            raise ValueError('slop is not supported when query_type is match')
        if qtype == u'phrase':
            if operator is not None:
                raise ValueError('operator is not supported when query_type is phrase')
            if max_fuzzy_distance is not None:
                raise ValueError('max_fuzzy_distance is not supported when query_type is phrase')
        return self._search('full_text_search', column, prefilter, [
            ('query', query), ('top_k', top_k), ('operator', operator), ('query_type', query_type),
            ('coverage_mode', coverage_mode), ('max_fuzzy_distance', max_fuzzy_distance),
            ('slop', slop), ('offset', offset),
        ])

    def schema(self):
        """按表 ID 和版本懒加载表描述，返回 SDK 原始响应。"""
        if self._table_id is None:
            raise ValueError('schema requires table_id')
        if self._version not in self._schemas:
            self._schemas[self._version] = self._client.describe_retrieval_table(
                table_id=self._table_id, version=self._version, config=self._config)
        return self._schemas[self._version]

    def _doris_name(self):
        """获取版本绑定使用的原始表名。"""
        if self._table is not None:
            return self._table
        schema = self.schema()
        return _field(schema, 'dorisName') or _field(_body(schema), 'dorisName')

    def _compile(self, params):
        """按子句顺序编译查询，表值函数始终使用字面量。"""
        if self._offset and self._limit is None:
            raise ValueError('offset requires limit')
        source = self._source or _table_sql(self._doris_name())
        if self._tvf is not None:
            function, args = self._tvf[0], self._tvf[1]
            tvf_head = u'"table" = %s' % _property(source)
            if self._version is not None:
                tvf_head = u'%s, "version" = %s' % (tvf_head, _property(self._version))
            source = u'%s(%s, %s)' % (_text(function), tvf_head, args)
        elif self._version is not None:
            source = u'%s FOR VERSION AS OF %d' % (source, self._version)
        proj_exprs = self._select if self._select else (self._group if self._group else ())
        projection = u', '.join(c._sql(params) for c in proj_exprs) or u'*'
        parts = [u'SELECT DISTINCT' if self._distinct else u'SELECT', projection, u'FROM', source]
        if self._where is not None:
            parts.extend([u'WHERE', self._where._sql(params)])
        if self._group:
            parts.extend([u'GROUP BY', u', '.join(c._sql(params) for c in self._group)])
        if self._having is not None:
            parts.extend([u'HAVING', self._having._sql(params)])
        if self._order:
            order = u', '.join(u'%s %s' % (i.expr._sql(params), i.direction) for i in self._order)
            parts.extend([u'ORDER BY', order])
        if self._limit is not None:
            parts.append(u'LIMIT %d' % self._limit)
        if self._offset is not None and self._offset > 0:
            parts.append(u'OFFSET %d' % self._offset)
        return u' '.join(parts)

    def to_sql(self):
        """返回带占位符的 SQL 和按出现顺序排列的参数列表。"""
        params = []
        return self._compile(params), params

    def to_literal_sql(self):
        """返回所有标量已转义并内联的 SQL。"""
        return self._compile(None)

    def _pins(self):
        """构造查询请求的版本绑定。"""
        if self._version is not None:
            return [{'dorisName': self._doris_name(), 'version': self._version}]
        return None

    def collect(self, mode=None, page_size=None, timeout_sec=None, max_rows=None, max_bytes=None,
                client_token=None, poll_timeout=300, poll_interval=0.5, wait_ms=5000,
                with_thumbnail=False, thumb_width=None):
        """执行查询并收集结果页，默认按行数限制选择页大小。

        ``poll_timeout`` 为客户端轮询时间预算（不含单次阻塞 HTTP 请求的传输耗时）；
        ``max_rows`` 同时透传至服务端并在客户端分页读取阶段强制上限。

        Returns:
            RetrievalResult: 包含列信息和行字典的结果集
        """
        if max_rows is not None:
            max_rows = _integer(max_rows, 0)
        if page_size is None:
            page_size = 100
            cap = self._limit
            if max_rows is not None:
                cap = max_rows if cap is None else min(cap, max_rows)
            if cap is not None and cap <= 100:
                page_size = next(size for size in _PAGE_SIZES if size >= cap)
        sql, params = self.to_sql()
        return self._client.execute_retrieval_query(
            engine_id=self._engine_id, sql=sql, params=params, version_pins=self._pins(),
            mode=mode, page_size=page_size, timeout_sec=timeout_sec, max_rows=max_rows, max_bytes=max_bytes,
            client_token=client_token, poll_timeout=poll_timeout, poll_interval=poll_interval, wait_ms=wait_ms,
            with_thumbnail=with_thumbnail, thumb_width=thumb_width, config=self._config)

    def head(self, n=10, **kwargs):
        """返回前 n 行结果集，不会扩大已设置的 limit()。"""
        n = _integer(n, 0)
        effective = n if self._limit is None else min(self._limit, n)
        return self.limit(effective).collect(**kwargs)

    def first(self, **kwargs):
        """返回首行字典，空结果返回 None，不会扩大已设置的 limit()。"""
        result = self.head(1, **kwargs)
        return result[0] if result else None

    def count(self, mode=None, timeout_sec=None, poll_timeout=300, poll_interval=0.5, wait_ms=5000):
        """统计结果行数；含聚合投影、分组、去重或分页限制时对子查询计数。"""
        counter = func.count().alias('cnt')
        has_agg = any(e._has_agg for e in self._select)
        if (self._distinct or self._group or self._having is not None or
                self._limit is not None or self._offset is not None or has_agg):
            inner_query = self if (self._limit is not None or self._offset is not None) else self._copy(_order=())
            inner, params = inner_query.to_sql()
            sql = u'SELECT %s FROM (%s) `_t`' % (counter._sql(None), inner)
        else:
            sql, params = self._copy(_order=(), _select=(counter,)).to_sql()
        result = self._client.execute_retrieval_query(
            engine_id=self._engine_id, sql=sql, params=params, version_pins=self._pins(), mode=mode,
            page_size=10, timeout_sec=timeout_sec, poll_timeout=poll_timeout,
            poll_interval=poll_interval, wait_ms=wait_ms, config=self._config)
        if not result:
            raise RetrievalQueryError(
                'Count query %s returned no rows' % result.query_id,
                query_id=result.query_id, state=RetrievalQueryState.SUCCEEDED,
                error_code='MALFORMED_RESULT')
        return int(result[0]['cnt'])

    def iter_rows(self, mode=None, page_size=100, timeout_sec=None, max_rows=None, max_bytes=None,
                  client_token=None, poll_timeout=300, poll_interval=0.5, wait_ms=5000,
                  with_thumbnail=False, thumb_width=None, raise_on_truncated=False):
        """开始迭代时提交查询，按需读取下一页并逐行返回字典。

        若服务端因字节上限或默认暂存限制截断结果，默认发出 ``UserWarning``，
        传 ``raise_on_truncated=True`` 时在迭代末尾抛出 ``RetrievalQueryError``。
        """
        sql, params = self.to_sql()
        result = _submit_and_wait(
            self._client, engine_id=self._engine_id, sql=sql, params=params, version_pins=self._pins(),
            mode=mode, page_size=page_size, timeout_sec=timeout_sec, max_rows=max_rows, max_bytes=max_bytes,
            client_token=client_token, poll_timeout=poll_timeout, poll_interval=poll_interval,
            wait_ms=wait_ms, config=self._config)
        for row in result._iter_rows(with_thumbnail, thumb_width, max_rows=max_rows):
            yield row
        if result._server_truncated:
            _handle_truncation(result, raise_on_truncated)

    def to_pandas(self, raise_on_truncated=False, **kwargs):
        """执行查询并转换为 pandas.DataFrame。

        注意：结果来自湖检索分页接口，向量列、长文本和媒体列可能为 preview/heavy/mediaKey
        占位对象；如需完整单元格值请使用 ``collect().get_row(...)``。若服务端截断结果，
        默认发出 ``UserWarning``，传 ``raise_on_truncated=True`` 时抛出 ``RetrievalQueryError``。
        """
        result = self.collect(**kwargs)
        if result._server_truncated:
            _handle_truncation(result, raise_on_truncated)
        return result.to_pandas()

    def _export_sql(self, config):
        """校验导出前置条件，并在存在单次 config 覆盖时隔离表描述缓存。"""
        if self._version is not None:
            raise ValueError(
                'Version-pinned export is not supported; clear version with .version(None) '
                'or pass query_id to create_retrieval_export()')
        query = self if config is None else self._copy(_config=config, _schemas={})
        return query.to_literal_sql()

    def export_parquet(self, bucket, prefix=None, name=None, columns=None, sign_media=None,
                       client_token=None, config=None):
        """提交 Parquet 导出任务，返回包含任务信息的响应。"""
        sql = self._export_sql(config)
        target = build_body([('bucket', bucket), ('prefix', prefix)])
        return self._client.create_retrieval_export(
            engine_id=self._engine_id, sql=sql, export_format=RetrievalExportFormat.PARQUET,
            target=target, name=name, columns=columns, sign_media=sign_media, client_token=client_token,
            config=self._config if config is None else config)

    def export_lance(self, database_id, table_name, path=None, name=None, columns=None,
                     sign_media=None, client_token=None, config=None):
        """提交 Lance 表导出任务，返回包含任务信息的响应。"""
        sql = self._export_sql(config)
        target = build_body([('databaseId', database_id), ('tableName', table_name), ('path', path)])
        return self._client.create_retrieval_export(
            engine_id=self._engine_id, sql=sql, export_format=RetrievalExportFormat.LANCE_TABLE,
            target=target, name=name, columns=columns, sign_media=sign_media, client_token=client_token,
            config=self._config if config is None else config)


class RetrievalQueryError(BceClientError):
    """检索任务失败、取消、过期、截断异常或客户端轮询超时。"""

    def __init__(self, message, query_id=None, state=None, error_code=None, error_message=None, retryable=False):
        """保留任务标识、状态及服务端错误信息。"""
        super(RetrievalQueryError, self).__init__(message)
        self.query_id = query_id
        self.state = state
        self.error_code = error_code
        self.error_message = error_message
        self.retryable = retryable


def _handle_truncation(result, raise_on_truncated):
    """在服务端结果被截断时告警或抛出异常。"""
    message = 'Retrieval query %s results were truncated by server limits' % result.query_id
    if raise_on_truncated:
        raise RetrievalQueryError(
            message, query_id=result.query_id, state=RetrievalQueryState.SUCCEEDED,
            error_code='RESULT_TRUNCATED', error_message=message, retryable=False)
    warnings.warn(message, UserWarning, stacklevel=3)


def _body(response):
    """优先读取原始 JSON，避免 SDK 转换用户列名和嵌套单元格的键。"""
    raw = _field(response, 'raw_data')
    if isinstance(raw, dict):
        return raw
    if raw:
        return json.loads(raw)
    data = BceResponse._to_dict(response)
    if isinstance(response, BceResponse):
        data.pop('metadata', None)
        data.pop('status_code', None)
    return data


def _task(response):
    """提取任务，兼容仅含原始响应体的情况。"""
    query = _field(response, 'query')
    return query if query is not None else _body(response)['query']


def _submit_and_wait(client, page_size, poll_timeout, poll_interval, wait_ms, config, **kwargs):
    """提交一次查询并等到成功终态，保留最后一次已知阶段用于长轮询。"""
    page_size = 100 if page_size is None else page_size
    if isinstance(page_size, bool) or not isinstance(page_size, compat.integer_types) or page_size not in _PAGE_SIZES:
        raise ValueError('page_size must be 10, 20, 50 or 100')
    max_rows = kwargs.get('max_rows')
    if max_rows is not None:
        _integer(max_rows, 0)
    query = _task(client.submit_retrieval_query(page_size=page_size, config=config, **kwargs))
    query_id = _field(query, 'queryId')
    deadline = _clock() + poll_timeout
    while True:
        state = _field(query, 'state')
        if state == RetrievalQueryState.SUCCEEDED:
            return RetrievalResult(client, query_id, query, page_size, config)
        if state in (RetrievalQueryState.FAILED, RetrievalQueryState.CANCELLED, RetrievalQueryState.EXPIRED):
            message = _field(query, 'errorMessage')
            raise RetrievalQueryError(
                'Retrieval query %s ended in state %s: %s' % (query_id, state, message or ''),
                query_id, state, _field(query, 'errorCode'), message,
                _field(query, 'errorRetryable', _field(query, 'retryable', False)))
        remaining = deadline - _clock()
        if remaining <= 0:
            message = 'Polling retrieval query %s timed out' % query_id
            raise RetrievalQueryError(message, query_id, state, 'POLL_TIMEOUT', message, True)
        wait = min(wait_ms, int(remaining * 1000)) if wait_ms is not None else None
        query = _task(client.get_retrieval_query(
            query_id=query_id, wait_ms=wait, known_phase=_field(query, 'phase'), config=config))
        if poll_interval and _field(query, 'state') in (RetrievalQueryState.PENDING, RetrievalQueryState.RUNNING):
            time.sleep(max(0, min(poll_interval, deadline - _clock())))


class RetrievalResult(object):
    """已完成的检索任务及其结果，支持迭代、下标访问和切片。"""

    def __init__(self, client, query_id, query, page_size, config=None):
        """从任务元数据初始化结果集，空结果也保留已知列信息。"""
        self._client = client
        self._config = config
        self._page_size = page_size
        self.query_id = query_id
        self.query = query
        self._set_columns(BceResponse._to_dict(_field(query, 'columns') or []))
        self._rows = []
        self.total_rows = _field(query, 'totalRows')
        self.truncated = bool(_field(query, 'truncated', False))
        self._server_truncated = self.truncated
        self._client_capped = False
        self.notes = _field(query, 'notes') or []

    def _set_columns(self, columns):
        """保存原始列名和每列的元数据，检测到重名列时报错避免静默覆盖。"""
        metas = [c if isinstance(c, dict) else {'name': c} for c in columns]
        names = [c['name'] for c in metas]
        seen = set()
        dups = []
        for col_name in names:
            if col_name in seen and col_name not in dups:
                dups.append(col_name)
            seen.add(col_name)
        if dups:
            raise ValueError(
                'Duplicate column name(s) in result: %s; use .alias() to disambiguate'
                % ', '.join(_text(d) for d in dups))
        self.column_metas = metas
        self._columns = names

    @property
    def columns(self):
        """按查询投影顺序返回原始列名。"""
        return self._columns

    @property
    def rows(self):
        """返回已收集的行字典列表。"""
        return self._rows

    def _iter_rows(self, with_thumbnail, thumb_width, max_rows=None):
        """根据结果页的翻页标记读取数据，逐页校验完整性并强制客户端 max_rows 上限。"""
        if max_rows is not None and max_rows == 0:
            if self.total_rows is None or self.total_rows > 0:
                self.truncated = True
                self._client_capped = True
            return
        pages = _field(self.query, 'totalPages') or _field(self.query, 'pageCount')
        if self.total_rows == 0 and not pages:
            return
        page_no = 1
        yielded = 0
        expected_offset = 0
        while True:
            data = _body(self._client.get_retrieval_query_page(
                query_id=self.query_id, page_no=page_no, page_size=self._page_size,
                with_thumbnail=with_thumbnail, thumb_width=thumb_width, config=self._config))
            if data.get('columns'):
                self._set_columns(data['columns'])
            info = data.get('page') or {}
            self.total_rows = _field(info, 'totalRows', self.total_rows)
            if _field(info, 'truncated', False):
                self._server_truncated = True
                self.truncated = True
            page_rows = data.get('rows') or []
            pages = _field(info, 'totalPages', pages)
            more = _field(info, 'hasMore')
            if more is None:
                more = bool(_field(info, 'nextPageToken') or (pages and page_no < pages))
            actual_page_no = _field(info, 'pageNo')
            if actual_page_no is not None and int(actual_page_no) != page_no:
                message = (
                    'Unexpected pageNo %s (expected %d) for retrieval query %s'
                    % (actual_page_no, page_no, self.query_id))
                raise RetrievalQueryError(
                    message, query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                    error_code='INCOMPLETE_RESULT', error_message=message, retryable=True)
            actual_offset = _field(info, 'rowOffset')
            if actual_offset is not None and int(actual_offset) != expected_offset:
                message = (
                    'Unexpected rowOffset %s (expected %d) for retrieval query %s'
                    % (actual_offset, expected_offset, self.query_id))
                raise RetrievalQueryError(
                    message, query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                    error_code='INCOMPLETE_RESULT', error_message=message, retryable=True)
            known_total = self.total_rows
            if known_total is None or known_total < 0:
                known_total = _field(self.query, 'rowsWritten')
            if known_total is not None and known_total >= 0:
                expected_in_page = min(self._page_size, max(0, known_total - expected_offset))
                if len(page_rows) < expected_in_page:
                    message = (
                        'Incomplete page %d for %s: expected %d rows, got %d'
                        % (page_no, self.query_id, expected_in_page, len(page_rows)))
                    raise RetrievalQueryError(
                        message, query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                        error_code='INCOMPLETE_RESULT', error_message=message, retryable=True)
            elif more and not page_rows:
                message = 'Empty non-final page %d for %s' % (page_no, self.query_id)
                raise RetrievalQueryError(
                    message, query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                    error_code='INCOMPLETE_RESULT', error_message=message, retryable=True)
            for idx, row in enumerate(page_rows):
                if isinstance(row, dict):
                    item = row
                else:
                    if len(row) != len(self.columns):
                        raise RetrievalQueryError(
                            'Row width %d does not match column count %d' % (len(row), len(self.columns)),
                            query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                            error_code='MALFORMED_RESULT')
                    item = dict(zip(self.columns, row))
                yield item
                yielded += 1
                if max_rows is not None and yielded >= max_rows:
                    if idx + 1 < len(page_rows) or more:
                        self.truncated = True
                        self._client_capped = True
                    return
            expected_offset += len(page_rows)
            if not more:
                if known_total is not None and known_total >= 0 and yielded < known_total:
                    message = (
                        'Incomplete retrieval result for %s: expected %d rows, got %d'
                        % (self.query_id, known_total, yielded))
                    raise RetrievalQueryError(
                        message, query_id=self.query_id, state=RetrievalQueryState.SUCCEEDED,
                        error_code='INCOMPLETE_RESULT', error_message=message, retryable=True)
                break
            page_no += 1

    def __len__(self):
        """返回实际收集的行数。"""
        return len(self.rows)

    def __iter__(self):
        """按结果顺序迭代行字典。"""
        return iter(self.rows)

    def __getitem__(self, index):
        """按下标或切片访问结果。"""
        return self.rows[index]

    def __bool__(self):
        """判断结果集是否非空。"""
        return bool(self.rows)

    __nonzero__ = __bool__

    def __repr__(self):
        """展示任务标识、行数和截断状态。"""
        return 'RetrievalResult(query_id=%r, rows=%d, truncated=%r)' % (self.query_id, len(self), self.truncated)

    def to_dicts(self):
        """返回逐行浅拷贝的字典列表。"""
        return [dict(row) for row in self._rows]

    def to_pandas(self):
        """按原始列顺序创建 pandas.DataFrame，仅在调用时加载 pandas。

        注意：向量列、长文本和媒体列可能保留分页接口的 preview/heavy/mediaKey 占位对象，
        需要完整值时请调用 :meth:`get_row`。
        """
        try:
            import pandas as pd
        except ImportError:
            raise ImportError('to_pandas() requires pandas. Install it with pip install pandas.')
        return pd.DataFrame(self._rows, columns=self._columns)

    def get_row(self, row_index, columns=None, config=None):
        """按从零开始的行号回查，保留原始列名和截断列信息。"""
        data = _body(self._client.get_retrieval_query_row(
            query_id=self.query_id, row_index=row_index, columns=columns,
            config=self._config if config is None else config))
        for name in ('rowIndex', 'truncatedColumns'):
            key = utils.pythonize_name(name)
            if key in data:
                data[name] = data.pop(key)
        return data

    def resolve_media(self, column=None, with_thumbnail=True, thumbnail_width=None, config=None):
        """按首次出现的顺序对媒体标识去重，每批最多解析 100 个。

        自动扫描时跳过未标记媒体的普通 JSON 列，且仅识别非空字符串类型的 ``mediaKey``。

        Args:
            column: 列名或列名列表、元组，默认扫描所有非纯 JSON 媒体候选列
            with_thumbnail: 是否返回缩略图
            thumbnail_width: 缩略图宽度
            config: 单次请求配置覆盖项

        Returns:
            dict: 以媒体标识为键的解析结果
        """
        meta_by_name = dict((m['name'], m) for m in self.column_metas if 'name' in m)
        if column is None:
            columns = [
                name for name in self.columns
                if not (meta_by_name.get(name, {}).get('category') == 'json'
                        and not meta_by_name.get(name, {}).get('media'))
            ]
        elif isinstance(column, compat.string_types):
            columns = [column]
        elif isinstance(column, (list, tuple)):
            columns = column
        else:
            raise TypeError('Expected a column name, list or tuple')
        keys = []
        seen = set()
        for row in self.rows:
            for name in columns:
                cell = row.get(name)
                if isinstance(cell, dict):
                    key = _field(cell, 'mediaKey')
                    if isinstance(key, compat.string_types) and key and key not in seen:
                        keys.append(key)
                        seen.add(key)
        result = {}
        for start in range(0, len(keys), 100):
            data = _body(self._client.resolve_retrieval_media(
                query_id=self.query_id, media_keys=keys[start:start + 100], with_thumbnail=with_thumbnail,
                thumbnail_width=thumbnail_width, config=self._config if config is None else config))
            for item in data.get('items') or []:
                item_key = _field(item, 'mediaKey')
                if isinstance(item_key, compat.string_types) and item_key:
                    result[item_key] = item
        return result
