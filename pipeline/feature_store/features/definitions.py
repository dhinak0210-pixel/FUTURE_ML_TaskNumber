from datetime import timedelta
from feast import Entity, FeatureView, Field, FileSource, ValueType
from feast.types import Float32, Int64, String

# Entities: The "What" we are tracking
sku = Entity(name="sku_id", join_keys=["sku_id"], description="Product SKU ID")
store = Entity(name="store_id", join_keys=["store_id"], description="Store Location ID")

# Data Sources: Where the features live (Parquet for offline)
sales_source = FileSource(
    path="/home/dhina/Templates/luxury-demand-forecasting/data/features/sales_features.parquet",
    event_timestamp_column="event_timestamp",
    created_timestamp_column="created_timestamp",
)

# Feature View: Time-series features for sales
sales_features_view = FeatureView(
    name="sales_features",
    entities=[sku, store],
    ttl=timedelta(days=1),
    schema=[
        Field(name="rolling_mean_7d", dtype=Float32),
        Field(name="rolling_mean_30d", dtype=Float32),
        Field(name="rolling_std_7d", dtype=Float32),
        Field(name="sales_lag_7d", dtype=Float32),
        Field(name="sales_lag_30d", dtype=Float32),
        Field(name="is_holiday", dtype=Int64),
        Field(name="temperature", dtype=Float32),
    ],
    online=True,
    source=sales_source,
    tags={"team": "luxury_ai"},
)
