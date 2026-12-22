# Questions for Emergent's Privacy Team (send to support@emergent.sh with the job ID)
Account: AI Advocate Ltd (company 16612244). Production app: https://aiadvocate.co.uk (Emergent-deployed, Emergent-managed MongoDB).
Please confirm in writing:

1. **Backup frequency.** How often are production database backups taken for this app: hourly or every 6 hours?
2. **Backup retention.** What is the longest any backup or recovery snapshot of this database is kept (daily, weekly, monthly and yearly tiers)? When it expires, is it permanently destroyed?
3. **Point-in-time recovery.** Is it enabled for this database, and how long is its recovery window?
4. **Removing data from backups.** Can individual records be removed from existing backups? If not, is expiry the only way backup copies are removed?
5. **Restores.** Can a restore happen without our request? Will we always be told before, and after, any restore of our production database? (We re-apply our deletion records after a restore.)
6. **Region.** In which country or region are the production database and its backups stored?
7. **Encryption.** Are backups encrypted at rest (AES-256)? Who at Emergent can access them, and is that access logged?
8. **AI gateway (Universal Key).** Does the gateway store or log prompts, uploaded content or model responses? If so, what is stored, for how long, where, and who can access it?
9. **AI model providers.** Through the gateway, which provider terms apply to Anthropic, OpenAI and Google requests (retention for abuse monitoring, and no training on our data)? Is zero data retention available?
10. **Object storage.** We keep a small deletion record (internal IDs and dates only) in Emergent Object Storage. What is its retention, region and backup policy?
11. **Email (Resend via Emergent).** How long are email contents and delivery logs kept?
12. **Processing agreement.** Please provide Emergent's data processing agreement (UK GDPR Article 28). Please also state the transfer mechanism used for UK personal data, for example the UK IDTA, the Addendum or the UK–US data bridge.
13. **Closing the hosting account.** If our Emergent hosting account closes, when are the production database and all its backups deleted?
