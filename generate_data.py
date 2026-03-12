import pandas as pd
from faker import Faker
import random

fake = Faker()
Faker.seed(42)
random.seed(42)

NUM_MERCHANTS = 50
NUM_REVIEWS = 150
NUM_TICKETS = 100

# 1. Generate Merchants Table
merchant_ids = [str(i) for i in range(NUM_MERCHANTS)]
business_types = ['Apparel', 'Restaurant', 'Sporting Goods', 'Bike Shop', 'Cafe']
tiers = ['Basic', 'Pro', 'Enterprise']

merchants_data = []
for m_id in merchant_ids:
    merchants_data.append({
        'merchant_id': 'M-' + m_id,
        'business_type': random.choice(business_types),
        'subscription_tier': random.choices(tiers, weights=[0.5, 0.3, 0.2])[0],
        'monthly_recurring_revenue': round(random.uniform(50, 1000), 2),
        'tenure_years': round(random.uniform(0.5, 10.0), 1)
    })

df_merchants = pd.DataFrame(merchants_data)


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
        'rating': str(template[1]) if random.random() >= 0.05 else "-1", # Set 5% of ratings to impossible values 
        'review_text': template[0],
        'date': fake.date_between(start_date='-1y', end_date='today'),
        'platform': random.choice(['iOS', 'Android'])
    })

df_reviews = pd.DataFrame(reviews_data)

# 3. Generate Support Tickets with Templated Text
ticket_categories = ['Hardware', 'Software', 'Billing', 'Onboarding']
ticket_descriptions = [
    "My card reader won't connect to the iPad via Bluetooth, again. We are considering switching POS providers.",
    "My card reader won't connect to the iPad via Bluetooth for the first time.",
    "eCom inventory sync is failing, showing out-of-stock for items we have.",
    "I was double charged for my Pro subscription this month.",
    "Need help setting up employee permissions for the new hires.",
    "The system freezes when trying to process a refund."
]

tickets_data = []
for _ in range(NUM_TICKETS):
    tickets_data.append({
        'merchantId': random.choice(merchant_ids),
        'ticketId': fake.unique.bothify(text='TKT-####'),
        'category': random.choice(ticket_categories),
        'description': random.choice(ticket_descriptions),
        'resolution': random.choice(['Resolved', 'Pending', 'Escalated']),
        'createdAt': fake.date_time_between(start_date='-1y', end_date='now')
    })

df_tickets = pd.DataFrame(tickets_data)

# Export to CSV to load into BigQuery
df_merchants.to_csv('./dbt_lightspeed_takehome/seeds/src_merchants.csv', index=False)
df_reviews.to_csv('./dbt_lightspeed_takehome/seeds/src_app_reviews.csv', index=False)
df_tickets.to_csv('./dbt_lightspeed_takehome/seeds/src_support_tickets.csv', index=False)

print("Synthetic data generated successfully!")