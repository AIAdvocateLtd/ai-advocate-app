# Shared login snippet notes for Family/Help UI tests (used inline in browser_automation scripts)
# 1. POST /api/auth/login in-page as qa.free5.preview; set aa_token, aa_terms, aa_welcomed, aa_lex_upl_ack, aa_cookie_consent=rejected, aa_lang
# 2. reload, dismiss "I understand — continue" geo modal
# 3. block **/api/lex/** (abort) unless mocking /api/lex/chat/stream with route.fulfill
