from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'TheSports Live Scraper API'
    sports_db_path: str = './data/sports.db'
    admin_refresh_token: str = 'change-me'
    scraper_base_url: str = 'https://thesports.today'
    scraper_api_base_url: str = 'https://h5-api.aoneroom.com/wefeed-h5api-bff'
    scraper_request_timeout: int = 20
    scraper_max_retries: int = 3
    scraper_refresh_live_seconds: int = 30
    scraper_refresh_upcoming_seconds: int = 300
    scraper_refresh_results_seconds: int = 600
    scraper_page_timeout_ms: int = 15000
    scraper_user_agent: str = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'


settings = Settings()
