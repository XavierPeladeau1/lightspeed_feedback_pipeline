import os
import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
Faker.seed(42)
random.seed(42)

NUM_MERCHANTS = 50
NUM_REVIEWS = 150
NUM_TICKETS = 100

# 1. Generate Merchants Table
merchant_ids = [fake.unique.uuid4() for _ in range(NUM_MERCHANTS)]
business_types = ['Apparel', 'Restaurant', 'Sporting Goods', 'Bike Shop', 'Cafe']
tiers = ['Basic', 'Pro', 'Enterprise']

merchants_data = []
for m_id in merchant_ids:
    merchants_data.append({
        'merchant_id': m_id,
        'business_type': random.choice(business_types),
        'subscription_tier': random.choices(tiers, weights=[0.5, 0.3, 0.2])[0],
        'monthly_recurring_revenue': round(random.uniform(50, 1000), 2),
        'tenure_years': round(random.uniform(0.5, 10.0), 1)
    })

df_merchants = pd.DataFrame(merchants_data)

# Inject your specific Montreal/Laval Running Store as an Enterprise client
special_merchant_id = merchant_ids[0]
df_merchants.loc[0, 'business_type'] = 'Running Apparel'
df_merchants.loc[0, 'subscription_tier'] = 'Enterprise'
df_merchants.loc[0, 'monthly_recurring_revenue'] = 1250.00
df_merchants.loc[0, 'tenure_years'] = 10.0

# 2. Generate App Store Reviews with Templated Text
review_templates = [
    ("The mobile app keeps crashing when I try to sync my online inventory.", 1),
    ("Love the new POS interface, it makes ringing up customers so much faster!", 5),
    ("Syncing between my Laval and Montreal locations is sometimes delayed.", 3),
    ("Customer support was useless when my terminal went offline.", 1),
    ("Solid platform, but the analytics dashboard is a bit confusing to read.", 4),
    ("Inventory sync is completely broken since the last update. Losing sales!", 1)
]

reviews_data = []
for _ in range(NUM_REVIEWS):
    template = random.choice(review_templates)
    reviews_data.append({
        'merchant_id': random.choice(merchant_ids) if random.random() >= 0.05 else None, # Set 5% of merchant ids to None (Unauthenticated reviews)
        'rating': template[1] if random.random() >= 0.05 else -1, # Set 5% of ratings to impossible values 
        'review_text': template[0], # [cite: 22]
        'date': fake.date_between(start_date='-1y', end_date='today'), # [cite: 23]
        'platform': random.choice(['iOS', 'Android']) # [cite: 24]
    })

df_reviews = pd.DataFrame(reviews_data)

# 3. Generate Support Tickets with Templated Text
ticket_categories = ['Hardware', 'Software', 'Billing', 'Onboarding']
ticket_descriptions = [
    "My card reader won't connect to the iPad via Bluetooth.",
    "eCom inventory sync is failing, showing out-of-stock for items we have.",
    "I was double charged for my Pro subscription this month.",
    "Need help setting up employee permissions for the new hires.",
    "The system freezes when trying to process a refund."
]

tickets_data = []
for _ in range(NUM_TICKETS):
    tickets_data.append({
        'merchant_id': random.choice(merchant_ids), # [cite: 28]
        'ticket_id': fake.unique.bothify(text='TKT-####'), # [cite: 29]
        'category': random.choice(ticket_categories), # [cite: 30]
        'description': random.choice(ticket_descriptions), # [cite: 31]
        'resolution': random.choice(['Resolved', 'Pending', 'Escalated']), # [cite: 32]
        'created_at': fake.date_time_between(start_date='-6m', end_date='now') # [cite: 33]
    })

df_tickets = pd.DataFrame(tickets_data)

# Export to CSV to load into BigQuery
df_merchants.to_csv('./dbt_lightspeed_takehome/seeds/merchants.csv', index=False)
df_reviews.to_csv('./dbt_lightspeed_takehome/seeds/app_reviews.csv', index=False)
df_tickets.to_csv('./dbt_lightspeed_takehome/seeds/support_tickets.csv', index=False)

print("Synthetic data generated successfully!")