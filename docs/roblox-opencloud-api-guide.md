# Configure a Roblox Open Cloud API key

Roblox API features read their key from the bot's token configuration. Sign in
to the Roblox account that will own the key before following these steps.

1. Open [Roblox Creator Hub](https://create.roblox.com).
2. Open **API Keys** and select **Create API Key**.
3. Give the key a descriptive name, such as `poxbot-opencloud-access`.
4. Grant the permissions required by the features you intend to use.
5. Configure any required access restrictions, then save and generate the key.
6. Copy the key into your local `.env` file using either supported name:

```dotenv
POXBOT_ROBLOX_OPEN_CLOUD_API_KEY=replace-with-your-api-key
```

The nested spelling is `TOKEN_CONFIG__ROBLOX_OPEN_CLOUD_API_KEY`. Use one
spelling consistently, then restart the bot to load the value. See
[the configuration reference](bot-environment-variables.md#tokens).

Treat the key like a password: do not commit it, include it in logs, or share
it publicly. Revoke and replace the key if it is exposed.

## Permissions

The screenshot shows asset read access as an example. Grant only the access
needed by the API operations you use; Creator Hub labels may change over time.

![Example asset read permission in Roblox Creator Hub](assets/roblox-opencloud-apikey-1.png)
