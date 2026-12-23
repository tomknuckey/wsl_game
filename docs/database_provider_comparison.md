# Database Provider Comparison

This comparison is for the WSL fantasy game's low-volume PostgreSQL
requirements. It assumes:

- A small database, normally below 1 GB.
- A few hundred users at most.
- Low traffic, with occasional short bursts during transfer windows.
- The app is hosted on Streamlit Community Cloud.
- Backups or exported database dumps are required.

Prices can change and cloud pricing varies by region. The figures below are
planning estimates, not quotations.

## Short Recommendation

Use **Neon Free** for the proof of concept and initial season.

It is the simplest option for this app because it:

- Has a permanent free tier.
- Provides managed PostgreSQL.
- Supports standard PostgreSQL connections.
- Scales to zero when inactive.
- Requires no infrastructure management.

The free tier has limited restore/history and is not a durable backup
solution by itself. Export the database regularly and before each season
archive.

Move to a paid Neon tier if the database needs more storage, compute, restore
history, or stronger operational guarantees.

## Cost and Capability Comparison

| Provider | Expected cost | Free tier / trial | Main advantages | Main disadvantages |
|---|---:|---|---|---|
| **Neon Free** | $0/month | Permanent free tier | Simple setup, PostgreSQL, scale-to-zero, pooled connections | 1 GB storage, 100 compute-hours/project, limited restore/history |
| **Neon Launch** | Roughly $16/month for a small side project | Pay-as-you-go | More compute/storage, restore history, usage-based billing | Costs vary with compute and storage |
| **AWS RDS PostgreSQL** | Free tier for eligible new AWS accounts; normally roughly $15–$30/month for a small single-AZ instance after free usage | 750 hours/month for eligible selected instances for 12 months | Mature managed service, many availability and backup options | More setup, region-dependent pricing, storage/I/O/backups can add cost |
| **Databricks Lakebase** | Usage-based; exact cost requires the Databricks calculator | 28-day free trial | Strong Databricks integration, autoscaling, scale-to-zero | More complex, likely overkill, exact pricing requires configuration |
| **Supabase Free** | $0/month | 500 MB, 2 active projects | Simple PostgreSQL, dashboard, optional APIs | Free project pauses after one week; no automatic backups |

## Neon

### Pros

- Lowest setup effort for this project.
- Permanent free tier with no credit card.
- Standard PostgreSQL connection and connection pooling.
- Scale-to-zero avoids compute charges when inactive.
- Paid tiers use usage-based billing.

### Cons

- Free tier is limited to 1 GB storage per project and 100 compute-hours.
- Free restore/history is limited.
- Free tier does not provide the operational guarantees of a paid production
  database.
- A database export is still needed for durable archival.

### Expected Cost

- **Proof of concept:** $0/month.
- **Initial low-volume season:** $0/month if usage stays within the free tier.
- **Paid side-project usage:** Neon's official pricing page gives a
  representative $16/month estimate for a small side project on Launch.

## AWS RDS for PostgreSQL

### Pros

- Mature managed PostgreSQL service.
- Flexible instance sizes and availability options.
- Automated backups and point-in-time recovery.
- Strong fit when the project already uses AWS.

### Cons

- More configuration than Neon.
- A small instance normally runs continuously, so it is less economical for
  a low-volume app.
- Instance, storage, I/O, backup, transfer, and optional features are billed
  separately.
- Region and instance selection have a large impact on cost.

### Expected Cost

For an eligible new AWS account, RDS's free tier includes 750 hours per month
of selected Single-AZ instances, 20 GB of general-purpose storage, and 20 GB
of backup storage for one year.

After free usage, a small single-AZ PostgreSQL instance is likely to cost
roughly **$15–$30/month** for compute, plus storage, I/O, backups, and data
transfer. Use the AWS Pricing Calculator with the exact region and instance
class for a quote.

For this low-volume game, AWS RDS is more infrastructure than is necessary
unless AWS is already being used.

## Databricks Lakebase

### Pros

- Managed PostgreSQL integrated with the Databricks platform.
- Autoscaling and scale-to-zero.
- Strong option for a Databricks-centric architecture.
- Useful if the app already uses Databricks data or features.

### Cons

- 28-day trial, then usage-based billing.
- Exact pricing requires a Databricks calculator/configuration.
- More complex than Neon for a small Streamlit app.
- Likely more expensive and harder to operate for this use case.

### Expected Cost

Databricks does not publish a simple fixed monthly price for Lakebase on the
product pricing page. It offers a 28-day free trial and bills by capacity-unit
hours. For this game, the cost should be calculated in the Databricks pricing
calculator using the expected minimum/maximum compute range and scale-to-zero
settings.

Unless Databricks is already required for other work, it is not the most
economical choice.

## Supabase

### Pros

- Simple managed PostgreSQL.
- Free tier is useful for a POC.
- Dashboard and optional APIs are convenient.

### Cons

- Free projects pause after one week of inactivity.
- Free tier has 500 MB database storage.
- Automatic backups are not included on the free tier.
- A paused project may add startup latency when it resumes.

### Expected Cost

- **Free tier:** $0/month.
- **Paid tier:** starts at $25/month, with project compute billed separately.

Supabase is a reasonable alternative if the pause and backup limitations are
acceptable. Neon is a better fit for this POC because it scales to zero without
pausing the project in the same way.

## Auth0 Cost

Auth0's free tier currently includes up to 25,000 monthly active users. This
game should remain on the free tier unless it grows beyond that limit or needs
paid features.

The POC uses Auth0's database connection and email verification. It does not
require a paid Auth0 plan.

## Final Decision

1. Use **Neon Free** for the POC.
2. Export and test restoring the Neon database before the season starts.
3. Move to **Neon Launch** if free-tier storage, compute, or restore history
   becomes insufficient.
4. Use **AWS RDS** only when AWS integration or stronger managed backup and
   availability features justify the extra setup and cost.
5. Use **Databricks Lakebase** only when Databricks is already the project's
   platform.

## Sources

- [Neon pricing](https://neon.com/pricing)
- [AWS RDS for PostgreSQL pricing](https://aws.amazon.com/rds/postgresql/pricing/)
- [Databricks Lakebase pricing](https://www.databricks.com/product/pricing/lakebase)
- [Supabase pricing](https://supabase.com/pricing)
- [Auth0 pricing](https://auth0.com/pricing)
