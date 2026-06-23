import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from load import load_crops, load_seeds, load_artisan_goods, load_artisan_tools

dotenv_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(dotenv_path=dotenv_path)

def clean_lists_for_mysql(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    #mysql doesn't accept lists so needed to break them down
    for col in df.columns:
        if df[col].apply(lambda x: isinstance(x, list)).any():
            df[col] = df[col].apply(lambda x: ", ".join(map(str, x)) if isinstance(x, list) else x)
    return df

def main():
    user = os.getenv("MYSQL_USER_NAME")
    password = os.getenv("MYSQL_USER_PASS")
    db_name = os.getenv("MYSQL_DB_NAME")
    
    engine = create_engine(f"mysql+pymysql://{user}:{password}@127.0.0.1:3306/{db_name}")
    
    print("Extracting data frames from files...")
    crops = load_crops()
    seeds = load_seeds()
    goods = load_artisan_goods()
    tools = load_artisan_tools()
    
    print("Formatting list columns to text strings for MySQL compatibility...")
    crops = clean_lists_for_mysql(crops)
    seeds = clean_lists_for_mysql(seeds)
    goods = clean_lists_for_mysql(goods)
    tools = clean_lists_for_mysql(tools)
    
    print("Writing flat tables into MySQL...")
    crops.to_sql(name="crops", con=engine, if_exists="replace", index=False)
    seeds.to_sql(name="seeds", con=engine, if_exists="replace", index=False)
    goods.to_sql(name="artisan_goods", con=engine, if_exists="replace", index=False)
    tools.to_sql(name="artisan_tools", con=engine, if_exists="replace", index=False)
    
    print("Database sync complete")

if __name__ == "__main__":
    main()