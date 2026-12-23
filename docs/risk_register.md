# Auth0 + Neon Plan Risk Register

This register covers the proof of concept and the planned migration to
Auth0, Neon PostgreSQL, and a separate season workflow.

## Risk Summary

The highest risks are:

1. Losing live data because the Neon Free tier has limited restore/history.
2. Auth0 redirect or cookie configuration failing in Streamlit Community
   Cloud.
3. A database migration or import producing incorrect team or transfer data.
4. A transfer-limit race if the full implementation does not preserve the POC
   row-lock pattern.
5. The POC passing without proving the complete production workflow.

## Risk Table

| Risk | Likelihood | Impact | Mitigation | Verification |
|---|---|---|---|---|
| Neon Free storage or compute limits are exceeded | Medium | High | Monitor usage; export the database; move to Neon Launch before the season starts if limits are close | Check Neon usage and storage before launch and during the season |
| Neon Free cannot restore a lost or damaged database | Medium | High | Keep regular database dumps outside Neon; test restoring them to a fresh database | Restore the latest dump and compare row counts and key records |
| A database dump is incomplete or cannot be restored | Low | High | Automate exports; use a documented restore command; keep multiple dated copies | Perform a restore test before launch and at the end of each season |
| Auth0 callback URLs are wrong or differ between local and deployed apps | High | High | Maintain separate local and production callback lists; test both environments | Complete login/logout locally and on the deployed app |
| Streamlit authentication cookies fail or expire unexpectedly | Medium | Medium | Use a strong cookie secret; test browser refresh, logout, and a second tab | Verify login persistence and logout behavior |
| Auth0 `sub` is missing or treated as a mutable value | Low | High | Require the `sub` claim; store it as the immutable account key; never use email as identity | Inspect the claim and test account reuse after logout/login |
| Email verification is not enabled or is bypassed | Medium | High | Enable required email verification in Auth0; test registration with an unverified account | Attempt to create a team before verification and confirm it is blocked |
| Password reset or password-change flows fail | Medium | Medium | Use Auth0-hosted flows; test reset and change before launch | Complete reset/change with a test account |
| Auth0 free-tier limits or feature changes affect the plan | Low | Medium | Monitor usage and provider terms; keep a migration option for the identity provider | Confirm MAU usage and required features before launch |
| Database credentials are committed or exposed | Low | High | Keep secrets in ignored files and Streamlit secrets; rotate credentials if exposed | Check Git history/status and verify secrets are not in source |
| Neon credentials are copied incorrectly | Medium | Medium | Use the exact pooled connection string and include `sslmode=require` | Run the initialization script and POC app successfully |
| The POC passes but the full app does not | Medium | High | Keep the POC small, but test the same OIDC, database, and transaction boundaries as production | Run a staged production-like deployment before migration |
| POC tables are mistaken for production tables | Medium | Medium | Use separate `poc_` tables and a separate POC entry point; document cleanup | Check table names and app entry point before deployment |
| POC cleanup deletes production data | Low | High | Use a separate Neon project or clearly isolated POC schema; never use cleanup SQL on production | Inspect the database name and table names before cleanup |
| Existing team or transfer data is imported incorrectly | Medium | High | Import with stable IDs; validate counts, totals, owners, and audit rows; keep the old store until verification | Reconcile source and database records before switching |
| Existing teams or players have duplicate or inconsistent IDs | Medium | High | Validate source IDs before import; reject duplicates; preserve a source-to-database mapping | Run import validation and investigate all rejected rows |
| Team-name uniqueness is too broad or case-sensitive | Medium | Medium | Define uniqueness within a season and normalize case/whitespace; enforce it in the database | Test case/whitespace duplicates and cross-season names |
| A team is created for the wrong authenticated account | Low | High | Use the server-side `sub` claim and database ownership checks; never trust a browser-supplied account ID | Test two accounts and attempt cross-account team access |
| A participant can submit a transfer for another team's ID | Low | High | Verify team ownership in the database transaction; use server-generated team IDs | Attempt cross-team writes with a test account |
| Concurrent transfers exceed the transfer limit | Medium | High | Lock the team row, count transfers, and insert in one transaction; test simultaneous writes | Run the concurrency script and repeat under load |
| The full transaction omits a validation step | Medium | High | Keep the POC transaction pattern and add explicit checks for window, roster, eligibility, and limit | Add focused tests for every validation branch |
| A correction changes the audit history incorrectly | Medium | High | Define correction semantics before implementation; preserve original rows and explicit correction links | Compare expected ledger rows and current roster after correction |
| A transfer is submitted outside the configured time window | Medium | High | Check the server time and rule deadlines inside the transaction | Test before start, at deadline, and after deadline |
| Database or app connection pools exhaust | Low | Medium | Use Neon pooled connections; keep transactions short; close connections | Run concurrent POC writes and monitor connection counts |
| Neon scale-to-zero causes a slow first request | Medium | Low | Accept the delay for a low-volume app or move to a paid tier if latency matters | Measure first-request latency after inactivity |
| Streamlit Community Cloud secrets differ from local secrets | Medium | Medium | Keep a secret shape example; verify production secret names and callback URI | Complete a deployed login and database connection test |
| Streamlit OIDC support differs from the local Streamlit version | Medium | High | Pin a Streamlit version that supports OIDC; test the same version in deployment | Confirm `st.login`, `st.user`, and `st.logout` in the deployed app |
| Provider API or product pricing changes | Medium | Low | Recheck provider terms before launch; keep provider choices documented | Review current pricing and limits before each season |
| The database schema changes without a migration process | Medium | High | Use versioned migrations; test upgrades and rollbacks against a copy | Apply migrations to a copied database and verify expected schema |
| The application has no rollback path | Medium | High | Keep the access-code/CSV path available until the database is verified; deploy with a reversible change | Perform a rollback rehearsal in staging |
| The season archive branch contains secrets or generated files | Low | High | Keep secrets ignored; review the archive branch before publishing; archive only required data | Inspect the branch file list and search for secret-like values |
| The season-specific branch strategy is not followed | Medium | Medium | Create a final tag and archive branch; use short-lived fixes; document merge order | Check branch history and confirm `main` contains only intended changes |
| The POC database is not exported before cleanup | Medium | Medium | Export the POC database before deleting it if any results are needed | Confirm the export exists and can be read |
| The POC concurrency script creates a fake account but no real Auth0 account | Low | Low | Treat it as a database concurrency test, not an authentication test | Confirm the script only tests database behavior |
| Unit tests pass but real Neon behavior differs | Medium | Medium | Add a live integration check and run the POC against Neon | Run initialization, login, team creation, transfer, and concurrency checks |
| Error messages expose database details or credentials | Low | Medium | Return generic participant-facing errors and keep detailed errors in logs | Test invalid inputs and connection failures |
| Account deletion or email-change behavior is undefined | Medium | Medium | Decide requirements before the full implementation; keep `sub` immutable | Review account lifecycle acceptance criteria |

## POC-Specific Risks

### POC schema is not a full production model

The POC has separate users, teams, rules, and transfers, but it does not
include seasons, initial picks, correction/audit rows, transfer windows,
roster membership, or player eligibility.

**Mitigation:** Treat the POC as a connectivity and concurrency test only.
Add those concepts to the production schema and test them separately.

### POC team creation only detects the existing account's team

The POC rejects a second team for the same subject, but it does not test
cross-season teams or a full account lifecycle.

**Mitigation:** Define one-team-per-user-per-season behavior and test it
against the production model.

### POC transfer validation is intentionally simplified

The POC only checks that two player IDs differ and that the transfer limit
has not been reached. It does not validate the window, outgoing roster
membership, incoming eligibility, or duplicate player selection.

**Mitigation:** Keep these checks in the full transaction and add focused
tests for every rule.

### POC concurrency test has no real authentication

The concurrency script creates a synthetic database subject and tests
database behavior only.

**Mitigation:** Use the POC app for authentication and team creation, then
use the script for database concurrency.

## Risk Prioritisation

### Before starting the POC

- Wrong Auth0 callback URLs
- Incorrect or exposed Neon credentials
- POC and production database confusion
- Streamlit version without OIDC support

### Before production migration

- Data import mismatch
- Incorrect account ownership
- Concurrent transfer-limit failure
- Missing email verification
- No database restore test
- No rollback path

### Before each season

- Neon usage limits
- Database export and restore
- Season-specific data isolation
- Final tag and archive branch
- Provider pricing or feature changes

## Residual Risk

No implementation eliminates every risk. The plan should be considered
acceptable only when the following evidence exists:

- Auth0 login/logout and email verification work locally and in deployment.
- Neon connection and schema initialization work from the deployment
  environment.
- Database dumps restore to a fresh database.
- Existing data reconciles with the database import.
- Concurrent transfer tests consistently produce one success and one limit
  error.
- A rollback rehearsal restores the access-code/CSV path.
- The season archive branch contains no credentials.
