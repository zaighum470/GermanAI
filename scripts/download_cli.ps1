$ProgressPreference = "SilentlyContinue"
Invoke-WebRequest -Uri "https://github.com/supabase/cli/releases/latest/download/supabase_linux_amd64" -OutFile "/tmp/opencode/supabase-cli"
Write-Host "Download done"
chmod +x "/tmp/opencode/supabase-cli" -ErrorAction SilentlyContinue
& "/tmp/opencode/supabase-cli" --version
