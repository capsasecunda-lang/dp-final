from requests import get
import sys
import pandas as pd

WHO_URL = 'https://ghoapi.azureedge.net/api/'
WORLDBANK_URL = 'https://api.worldbank.org/v2/country/all/indicator/'
BIGMAC_URL = 'https://raw.githubusercontent.com/TheEconomist/big-mac-data/master/output-data/big-mac-full-index.csv'


# downloads 1 indicator from the WHO api and returns all of its rows
# the api gives back json, after .json() it is a dictionary and the rows are in the list under 'value'
def get_who_data(indicator):
    response = get(WHO_URL + indicator)

    # status code 200 means it worked, otherwise we stop the script (like 404 error)
    if response.status_code != 200:
        print(f"Received a HTTP {response.status_code} ERROR for {indicator}")
        sys.exit(1)

    # .json() turns the json into a dictionary
    # 'value' is where all the data is stored as a list of disctionaries (that serve as rows)
    return response.json()['value']


# gets the beer price from the WHO data, we only keep beer in local currency for the given year
# value is the price as text with the currency (eg 'EUR 2.21'), comments sometimes says where and when it was collected
def get_beer_price(year):
    rows = get_who_data('TAXBEV_PRICE')

    data = []

    # if a row fufills all three criteria then the data is appended
    for row in rows:
        if row['Dim2'] != 'BEVERAGE_BEV_BEER':
            continue
        if row['Dim3'] != 'PRICE_PRICE_IN_CURRENCY':
            continue
        if row['TimeDim'] != year:
            continue

        data.append([row['SpatialDim'], row['NumericValue'], row['Value'], row['Comments']])

    return pd.DataFrame(data, columns=['iso3', 'beer_price_local', 'beer_price_text', 'comment'])


# gets the total tax on beer from the WHO data for the given year, this is a % of the beer price
def get_beer_tax(year):
    rows = get_who_data('TAXBEV_TOTALTAXES')

    data = []

    for row in rows:
        if row['Dim2'] != 'BEVERAGE_BEV_BEER':
            continue
        if row['TimeDim'] != year:
            continue

        data.append([row['SpatialDim'], row['NumericValue']])

    return pd.DataFrame(data, columns=['iso3', 'beer_tax_share_pct'])


# downloads 1 indicator from the world bank api for the given year, value_name is the name of the value column
# per_page is 400 because the default is only 50 rows and there are 266 for 2024
def get_worldbank_data(indicator, year, value_name):
    response = get(WORLDBANK_URL + indicator + '?date=' + str(year) + '&format=json&per_page=400')

    if response.status_code != 200:
        print(f"Received a HTTP {response.status_code} ERROR for {indicator}")
        sys.exit(1)

    # the world bank gives back a list of 2 things: [info about the request, the actual records]
    records = response.json()[1]

    data = []

    for record in records:
        code = record['countryiso3code']
        value = record['value']

        # groups like 'high income' have no code and some countries have no value for this year, we skip both
        # groups that do have a code (eg WLD for world) stay in, they drop out later when we merge with the who data
        # Countries like Argentina have no PPP so they drop out too
        if code == '' or value is None:
            continue

        data.append([code, record['country']['value'], value])

    return pd.DataFrame(data, columns=['iso3', 'country', value_name])


# gets the big mac index, this is just a csv on github so we dont need an api
# date is the release we want, the mask only keeps the rows of that release
def get_bigmac(date):
    df = pd.read_csv(BIGMAC_URL)
    df = df[df['date'] == date]

    df = df[['iso_a3', 'name', 'local_price', 'dollar_ex', 'dollar_price']]
    df.columns = ['iso3', 'country', 'bigmac_price_local', 'dollar_ex', 'bigmac_price_usd']

    return df


# saves a dataframe as a csv in the data folder and prints how many rows it has so we can check it
def save_csv(df, filename):
    df.to_csv('data/' + filename, index=False)
    print(f"{filename}: {len(df)} rows")


# here we download everything for 2024 and save it, big mac uses the july 2024 release so it matches the who data
# gdp is only needed for the extension
def main():
    beer_price = get_beer_price(2024)
    save_csv(beer_price, 'who_beer_price_2024.csv')

    beer_tax = get_beer_tax(2024)
    save_csv(beer_tax, 'who_beer_tax_2024.csv')

    ppp = get_worldbank_data('PA.NUS.PRVT.PP', 2024, 'ppp')
    save_csv(ppp, 'worldbank_ppp_2024.csv')

    gdp = get_worldbank_data('NY.GDP.PCAP.CD', 2024, 'gdp_per_capita_usd')
    save_csv(gdp, 'worldbank_gdp_2024.csv')

    bigmac = get_bigmac('2024-07-01')
    save_csv(bigmac, 'bigmac_2024.csv')


if __name__ == "__main__":
    main()
