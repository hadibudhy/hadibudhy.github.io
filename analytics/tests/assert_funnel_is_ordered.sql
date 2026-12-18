select event_date
from {{ ref('fct_product_funnel') }}
where purchase_sessions > cart_sessions
   or cart_sessions > view_sessions
   or view_sessions > identified_sessions
   or purchase_session_rate not between 0 and 1
   or abs(purchase_session_rate * identified_sessions - purchase_sessions) > 0.000001
