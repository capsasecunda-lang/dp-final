import pandas as pd


# loads the 5 csv files that data_retrieval.py made and returns them as dataframes
# gdp was downloaded for an extension that we did not end up doing
def load_data():
    beer_price = pd.read_csv('data/who_beer_price_2024.csv')
    beer_tax = pd.read_csv('data/who_beer_tax_2024.csv')
    ppp = pd.read_csv('data/worldbank_ppp_2024.csv')
    gdp = pd.read_csv('data/worldbank_gdp_2024.csv')
    bigmac = pd.read_csv('data/bigmac_2024.csv')

    return beer_price, beer_tax, ppp, gdp, bigmac


# merges the who beer price, the who beer tax, the world bank ppp and the big mac into 1 table on the country code
# how='inner' only keeps countries that are in all 3, so groups like WLD and countries without a ppp drop out
# how='left' for the big mac keeps every country, countries without a big mac get NaN in the big mac columns
# validate='one_to_one' stops with an error if a country is in a table twice
def merge_data(beer_price, beer_tax, ppp, bigmac):
    # we only keep the columns we need, the comment column is only for the limitations so we leave it out
    beer_price = beer_price[['iso3', 'beer_price_local', 'beer_price_text']]
    beer = pd.merge(beer_price, beer_tax, on='iso3', how='inner', validate='one_to_one')
    beer = pd.merge(beer, ppp, on='iso3', how='inner', validate='one_to_one')

    # the beer table already has a country column from the ppp, so we leave the big mac one out, otherwise merge makes country_x and country_y
    # bigmac_price_usd is not needed for the calculations but we keep it for the hover info on the map
    bigmac = bigmac[['iso3', 'bigmac_price_local', 'bigmac_price_usd']]
    beer = pd.merge(beer, bigmac, on='iso3', how='left', validate='one_to_one')

    return beer

# adds all the calculated columns to the beer table
# 1. the beer price without tax
# 2. every price in international dollars (local price / ppp), this takes out how expensive a country is in general
# 3. the gap: how far each country is from the typical (median) country, in %
# 0% means the index matches the official ppp, +30% means the index says the country is 30% more expensive than the ppp does
def add_calculations(beer):
    # the tax share is a % of the price, so a 40% tax means 60% of the price is left without tax
    beer['beer_price_no_tax_local'] = beer['beer_price_local'] * (1 - beer['beer_tax_share_pct'] / 100)

    # prices in international dollars, countries without a big mac get NaN here automatically
    beer['beer_price_intl'] = beer['beer_price_local'] / beer['ppp']
    beer['beer_no_tax_price_intl'] = beer['beer_price_no_tax_local'] / beer['ppp']
    beer['bigmac_price_intl'] = beer['bigmac_price_local'] / beer['ppp']

    # gaps for the map, the median is taken over all countries that have that price
    # median() skips NaN, so for the big mac it only uses the countries that have a big mac
    beer['beer_gap_pct'] = (beer['beer_price_intl'] / beer['beer_price_intl'].median() - 1) * 100
    beer['beer_no_tax_gap_pct'] = (beer['beer_no_tax_price_intl'] / beer['beer_no_tax_price_intl'].median() - 1) * 100
    beer['bigmac_gap_pct'] = (beer['bigmac_price_intl'] / beer['bigmac_price_intl'].median() - 1) * 100

    # gaps for the comparison with the big mac, here the beer median is only taken over the countries that also have a big mac
    # so beer and the big mac are measured on exactly the same countries
    has_bigmac = beer['bigmac_price_local'].notna()
    beer_median = beer[has_bigmac]['beer_price_intl'].median()
    beer_no_tax_median = beer[has_bigmac]['beer_no_tax_price_intl'].median()

    # where() keeps the value for countries with a big mac and puts NaN for the rest, because they are not part of the comparison
    beer['beer_gap_vs_bigmac_pct'] = ((beer['beer_price_intl'] / beer_median - 1) * 100).where(has_bigmac)
    beer['beer_no_tax_gap_vs_bigmac_pct'] = ((beer['beer_no_tax_price_intl'] / beer_no_tax_median - 1) * 100).where(has_bigmac)

    # round all numbers to 3 decimals, this is done last so the calculations above use the full numbers
    beer = beer.round(3)

    return beer

# prints the countries that were in the table before the merge but not after, so we know what we lost
# we use tolist() because 'in' on a pandas column checks the index and not the values
# we convert to lists and go through them in a loop
def print_dropped(before, after):
    for code in before['iso3'].tolist():
        if code not in after['iso3'].tolist():
            print(f"dropped: {code}")


def main():
    beer_price, beer_tax, ppp, gdp, bigmac = load_data()

    # check that everything loaded, these should be the same numbers that data_retrieval.py printed
    print(f"beer price: {len(beer_price)} rows")
    print(f"beer tax: {len(beer_tax)} rows")
    print(f"ppp: {len(ppp)} rows")
    print(f"gdp: {len(gdp)} rows")
    print(f"big mac: {len(bigmac)} rows")

    # print(beer_price.head())

    beer = merge_data(beer_price, beer_tax, ppp, bigmac)
    # print(f"beer table: {len(beer)} countries")
    # the 11 countries that were dropped have no world bank ppp for 2024, like ARG, VEN and MMR
    # print_dropped(beer_price, beer)

    # notna() is True where there is a big mac price, sum() counts the Trues
    # print(f"countries with a big mac price: {beer['bigmac_price_local'].notna().sum()}")

    # big mac countries that are not in the beer table, eg USA and EUZ
    # print_dropped(bigmac, beer)

    print(beer.head())

    beer = add_calculations(beer)

    # check a few countries
    print(beer[['iso3', 'beer_gap_pct', 'beer_no_tax_gap_pct', 'bigmac_gap_pct', 'beer_gap_vs_bigmac_pct']].round(1))

    beer.to_csv('data/beer_processed.csv', index=False)
    print(f"saved data/beer_processed.csv with {len(beer)} countries")

if __name__ == "__main__":
    main()
