try {
  const SUPABASE_URL = "https://igjpgwvyikticteettvn.supabase.co/rest/v1/";
  const SUPABASE_KEY = "sb_publishable_mUKwLkupJaoOFiakD3nFgA_4awreL3m";

  window.supabaseClient = window.supabase.createClient(
    SUPABASE_URL,
    SUPABASE_KEY
  );

  window.supabaseConfigError = "sem erro";

} catch (error) {
  window.supabaseConfigError = error.message;
}
