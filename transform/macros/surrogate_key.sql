{% macro surrogate_key(column_expression) -%}
    md5(cast({{ column_expression }} as varchar))
{%- endmacro %}
