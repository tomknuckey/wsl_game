# Auth0 + Neon Proof of Concept

## Goal

Prove the four uncertain parts before implementing the full season workflow:

1. Streamlit OIDC can log in and out through Auth0.
2. A Streamlit app can connect to Neon PostgreSQL.
3. A signed-in account can create one team.
4. Concurrent transfer writes are serialized and cannot exceed the limit.

The proof uses a separate Streamlit entry point and POC tables. It does not
change the live app or its access-code workflow.

## Success Criteria

- Auth0 returns a stable `sub` claim.
- The POC app reads the Neon connection string from Streamlit secrets.
- One account can create one team, and a second team is rejected.
- A transfer save checks ownership and uses a database row lock.
- Two simultaneous saves produce exactly one success and one limit error.
- The POC database can be initialized and cleaned up from scripts.

## Files

- `proof_of_concept_app.py`: separate Streamlit application.
- `utils/poc_database.py`: PostgreSQL connection and transaction helper.
- `database/poc_schema.sql`: POC schema and one-transfer rule.
- `scripts/poc_initialize.py`: initialize the POC schema.
- `scripts/poc_concurrency_check.py`: test concurrent writes.
- `.streamlit/secrets.toml.example`: secret shape without real credentials.

## Manual Setup

The following steps use Windows PowerShell and assume the repository is the
current directory.

### 1. Create the Neon project

1. Open <https://console.neon.tech> and sign in.
2. Choose **Create a project**.
3. Name it `wsl-game-poc`.
4. Choose the **Free** plan.
5. Select the region closest to you.
6. Keep the recommended PostgreSQL version and default database/branch.
7. Create the project.
8. Open **Connection Details**.
9. Select a **pooled** connection.
10. Copy the connection string. It will resemble:

   ```text
   postgresql://USERNAME:PASSWORD@HOST-pooler.REGION.aws.neon.tech/neondb?sslmode=require
   ```

Keep this connection string private. It contains the database password.

### 2. Create the Auth0 application

1. Open <https://manage.auth0.com> and sign in.
2. Open **Applications > Applications**.
3. Choose **Create Application**.
4. Name it `WSL Game POC`.
5. Select **Regular Web Applications**.
6. Open the application's **Settings** tab.
7. Under **Allowed Callback URLs**, add:

   ```text
   http://localhost:8501/oauth2callback
   ```

8. Under **Allowed Logout URLs**, add:

   ```text
   http://localhost:8501/oauth2callback
   ```

9. Keep the application type as **Regular Web Application**.
10. Save the changes.
11. Open the application's **Connections** tab.
12. Enable the **Username-Password-Authentication** database connection.
13. Copy the **Domain**, **Client ID**, and **Client Secret**.

The Auth0 domain is only the hostname, for example
`example-region.auth0.com`. Do not include `https://` in the domain.

The server metadata URL is:

```text
https://YOUR_AUTH0_DOMAIN/.well-known/openid-configuration
```

### 3. Create the local secret file

From the repository root:

```powershell
Copy-Item ".streamlit\secrets.toml.example" ".streamlit\secrets.toml"
```

Open `.streamlit\secrets.toml` and replace every placeholder:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "REPLACE_WITH_A_STRONG_RANDOM_SECRET"
client_id = "REPLACE_WITH_AUTH0_CLIENT_ID"
client_secret = "REPLACE_WITH_AUTH0_CLIENT_SECRET"
server_metadata_url = "https://REPLACE_WITH_AUTH0_DOMAIN/.well-known/openid-configuration"

[neon]
database_url = "postgresql://REPLACE_WITH_NEON_CONNECTION_STRING"
```

Generate a strong cookie secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the generated value into `cookie_secret`.

The `.streamlit\secrets.toml` file is ignored by Git. Do not paste its contents
into a chat, issue, commit, or screenshot.

### 4. Set the database URL for the scripts

In the same PowerShell window, set the Neon connection string:

```powershell
$env:NEON_DATABASE_URL = "postgresql://..."
```

The environment variable must be set again whenever you open a new PowerShell
window.

### 5. Install the project dependencies

```powershell
python -m pip install -r requirements.txt
```

If the repository already has a virtual environment, activate it before
running this command.

Run the POC unit tests:

```powershell
python -m unittest tests.test_poc_database
```

Success output should show 6 tests passing.

### 6. Initialize the POC database

```powershell
python -m scripts.poc_initialize
```

Success output:

```text
Proof-of-concept database initialized.
```

This creates the POC tables and sets the transfer limit to one. It is safe to
run again.

### 7. Start the POC app

```powershell
python -m streamlit run proof_of_concept_app.py
```

Open <http://localhost:8501>.

If Streamlit opens on another port, update both the Auth0 callback URL and
the `redirect_uri` value to use that port.

GOT TO HERE

### 8. Test login and team creation

1. Choose **Log in with Auth0**.
2. Complete Auth0 login or registration.
3. Confirm the app displays your name and logout button.
4. Enter a team name and choose **Create team**.
5. Confirm the app displays a team ID.
6. Refresh the page and confirm the same team is loaded.

The POC stores Auth0's `sub` claim as the account key. The app should not use
email or display name as an account identifier.

### 9. Test a transfer

1. Enter an outgoing player ID, such as `player-out`.
2. Enter a different incoming player ID, such as `player-in`.
3. Choose **Save transfer**.
4. Confirm the transfer ID appears.
5. Confirm the transfer appears in the saved-transfers table.
6. Try a second transfer.
7. Confirm the app reports that the transfer limit has been reached.

### 10. Test concurrent writes

This step can be deferred. Simultaneous transfers are unlikely for this
low-volume game, so it is not required before starting the full app
implementation.

In a second PowerShell window, set the database URL again:

```powershell
$env:NEON_DATABASE_URL = "postgresql://..."
python -m scripts.poc_concurrency_check
```

Success output:

```text
Concurrency check passed: exactly one transfer was saved.
```

The script creates a temporary account, starts two database writes at the same
time, and deletes the temporary account afterward.

The full app should still use the database transaction and team-row lock
proved by this test. The concurrency script can be run later to verify that
the same behavior remains correct after the production schema is added.

### 11. Test the deployed app

For Streamlit Community Cloud:

1. Add the Auth0 and Neon values to the app's **Settings > Secrets**.
2. Use the deployed callback URL, for example:

   ```text
   https://YOUR_APP.streamlit.app/oauth2callback
   ```

3. Add that URL to Auth0's **Allowed Callback URLs**.
4. Add the deployed callback URL to **Allowed Logout URLs**.
5. Change `redirect_uri` in Streamlit secrets to the deployed callback URL.
6. Redeploy the app.
7. Repeat the login, team, transfer, and concurrency checks.

Do not use `localhost` callback URLs in the deployed app.

## Troubleshooting

- **Auth0 redirects back with an error:** Check the callback URL exactly,
  including `http`/`https`, host, port, and `/oauth2callback`.
- **Auth0 login shows no database connection:** Open the Auth0 application's
  **Connections** tab and enable **Username-Password-Authentication**.
- **Streamlit says auth is not configured:** Confirm `[auth]` is present in
  `.streamlit\secrets.toml` and that every value is non-empty.
- **Neon connection fails:** Confirm the connection string includes
  `?sslmode=require`, the password was copied correctly, and the Neon project is
  active.
- **The POC database script cannot connect:** Confirm `NEON_DATABASE_URL` is
  set in the current PowerShell window.
- **The team is not created:** Check the Neon project for a table creation
  error and run `python -m scripts.poc_initialize` again.
- **A second transfer succeeds:** Stop testing and run
  `python -m scripts.poc_concurrency_check`; this indicates a transaction or
  row-lock problem.

## Cleanup

The POC tables are separate from the live app. To remove the POC data from
Neon, delete the POC tables in the Neon SQL editor:

```sql
DROP TABLE IF EXISTS poc_transfers;
DROP TABLE IF EXISTS poc_teams;
DROP TABLE IF EXISTS poc_transfer_rules;
DROP TABLE IF EXISTS poc_users;
```

Delete the Neon project when it is no longer needed. Remove the local
`.streamlit\secrets.toml` file if you do not want credentials retained on the
machine.

## Provider Decisions

- Use Auth0 as the identity provider.
- Use the provider's `sub` claim as the immutable account key.
- Keep email and display name as editable/display data.
- Use Neon Free for the POC and for the initial low-volume implementation.
- Keep POC credentials outside Git.

See the [database provider comparison](database_provider_comparison.md) for
Neon, AWS RDS, Databricks Lakebase, and Supabase costs and trade-offs.

See the [Auth0 + Neon plan risk register](risk_register.md) for likelihood,
impact, mitigation, and verification of the main risks.

## Next Step

After the POC passes, migrate the proven connection and transaction patterns
into the full database model. Do not begin the full migration until the
Auth0 redirect and Neon connection have been verified in the deployment
environment.

The concurrent-write check can be completed later. The full implementation
must retain the concurrency-safe transaction and team-row lock, even if the
check is deferred.
