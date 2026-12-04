import pandas as pd
import plotly.graph_objects as go


# loads the processed table that data_processing.py made
def load_data():
    return pd.read_csv('data/beer_processed.csv')


# makes 1 map layer (trace) for 1 gap column
# hover_column is the extra info shown when you hover over a country, hover_label is the name shown in front of it
# visible decides if this layer is shown when the map opens
def make_layer(df, gap_column, hover_column, hover_label, visible):
    # mask that only keeps countries that have a value for this gap, eg the big mac layer only has 37 countries
    df = df[df[gap_column].notna()]

    layer = go.Choropleth(
        # plotly has iso built in so it knows CZE is Czech Rep.
        locations=df['iso3'],
        # the color of the country
        z=df[gap_column],
        # display text
        text=df['country'],
        # extra column shoen in the hover box
        customdata=df[hover_column],
        # every layer gets the same colour range so the same colour means the same thing when you switch
        # -100 to 100 is symmetric so 0% is in the middle, countries outside the range get the darkest colour but hover shows the real number
        zmin=-100,
        zmax=100,
        # RdBu goes from red to blue, reversed so red is more expensive than the ppp says and blue is cheaper
        colorscale='RdBu',
        reversescale=True,
        colorbar_title='gap to<br>official PPP (%)',
        # border between countries
        marker_line_color='white',
        marker_line_width=0.5,
        # %{text} is the country name, %{z} the gap and %{customdata} the hover column, <extra></extra> hides the trace name box
        hovertemplate='<b>%{text}</b><br>gap: %{z:.1f}%<br>' + hover_label + ': %{customdata}<extra></extra>', visible=visible,
    )

    return layer


def main():
    df = load_data()

    titles = ['Beer price vs official PPP: how far each country is from the typical country',
              'Beer price without alcohol tax vs official PPP',
              'Big Mac price vs official PPP']

    # 1 layer per index, only the first one is visible when the map opens
    fig = go.Figure()
    fig.add_trace(make_layer(df, 'beer_gap_pct', 'beer_price_text', 'beer price', True))
    fig.add_trace(make_layer(df, 'beer_no_tax_gap_pct', 'beer_tax_share_pct', 'tax share (%)', False))
    fig.add_trace(make_layer(df, 'bigmac_gap_pct', 'bigmac_price_usd', 'big mac price (US$)', False))

    # 1 button per layer, the visible list has 1 True/False per layer in the order they were added above
    # so [False, True, False] means hide beer, show beer without tax, hide big mac
    buttons = [
        {'label': 'Beer', 'method': 'update',
         'args': [{'visible': [True, False, False]}, {'title.text': titles[0]}]},
        {'label': 'Beer without tax', 'method': 'update',
         'args': [{'visible': [False, True, False]}, {'title.text': titles[1]}]},
        {'label': 'Big Mac', 'method': 'update',
         'args': [{'visible': [False, False, True]}, {'title.text': titles[2]}]},
    ]

    # countries without data are not part of any layer, so they show up in the land colour (grey)
    fig.update_layout(
        title_text=titles[0],
        geo={'projection_type': 'natural earth', 'showframe': False, 'showcountries': True,
             'showland': True, 'landcolor': 'lightgrey'},
        updatemenus=[{'buttons': buttons, 'direction': 'down', 'active': 0,
                      'x': 0, 'xanchor': 'left', 'y': 1.08, 'yanchor': 'top'}],
        height=650,
    )

    # saves the interactive map as a html file you can open in any browser
    fig.write_html('map.html')
    print('saved map.html')

    # opens the map in your browser
    fig.show()


if __name__ == "__main__":
    main()
