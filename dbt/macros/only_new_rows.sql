{# In an incremental run, keep the rows loaded after those of the table. Also works when the table
   is still empty: max() is then null, and a comparison with null would keep nothing, forever. #}
{% macro only_new_rows(column) -%}
    {%- if is_incremental() %}
    where
        {{ column }} > (
            select coalesce(max(existing.{{ column.split('.')[-1] }}), cast('1900-01-01' as timestamp))
            from {{ this }} as existing
        )
    {%- endif %}
{%- endmacro %}
