from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from risk import score_customers

st.set_page_config(page_title='Bank Customer Churn | Executive Review', layout='wide')
BLUE, GREY, INK = '#2a78d6', '#c9c7bf', '#1d1c1a'
st.markdown('''<style>
.stApp {background:#f6f6f3;color:#1d1c1a} .block-container{max-width:1280px;padding-top:2rem;padding-bottom:2rem} 
[data-testid="stVerticalBlockBorderWrapper"]{background:white;border:1px solid #e4e2da;border-radius:10px} 
.kpi-label{font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;color:#6b6a64;font-weight:600}.kpi-value{font-size:32px;font-weight:700;letter-spacing:-.03em}.kpi-note{font-size:12px;color:#6b6a64;min-height:36px}.badge{display:inline-block;border-radius:20px;padding:3px 9px;font-size:11px;font-weight:600;margin:5px 0}.chart-title{font-size:17px;font-weight:700;line-height:1.35}.chart-note{font-size:12px;color:#6b6a64} h1{font-size:29px!important;letter-spacing:-.025em}
</style>''', unsafe_allow_html=True)

@st.cache_data
def load_data():
    d=pd.read_csv(Path(__file__).with_name('bank_customers.csv'))
    d['Activity']=d.active_member.map({0:'Inactive',1:'Active'})
    d['Products']=d.products_number.astype(str)+' products'
    d['Risk'], metrics = score_customers(d)
    return d, metrics

def summarize(d, keys):
    return d.groupby(keys, observed=True).churn.agg(Customers='size', Churned='sum', Rate='mean').reset_index()

def age_summary(d,full,group_count):
    # Partition the full integer age range into contiguous, nearly equal-width bands.
    # Fixed boundaries for a given group count keep comparisons stable under filters.
    lo,hi=int(full.age.min()),int(full.age.max())
    edges=np.linspace(lo,hi+1,group_count+1).astype(int)
    labels=[str(a) if b==a+1 else f'{a}–{b-1}' for a,b in zip(edges[:-1],edges[1:])]
    work=d.assign(AgeGroup=pd.cut(d.age,bins=edges,labels=labels,right=False,include_lowest=True))
    out=work.groupby('AgeGroup',observed=False).churn.agg(Customers='size',Churned='sum',Rate='mean').reset_index()
    out['AgeGroup']=out.AgeGroup.astype(str)
    return out

def status(rate,target):
    if rate<=target: return 'On track','#0a6e0a','#e3f2e3'
    if rate<=target*1.25: return 'Watch','#7a5000','#fbefd2'
    return 'Action needed','#b42323','#fbe3e3'

def kpi(col,label,value,note,state=None,help_text=None):
    with col:
        with st.container(border=True):
            badge='' if state is None else f'<span class="badge" style="color:{state[1]};background:{state[2]}">● {state[0]}</span>'
            if help_text:
                label_col, help_col = st.columns([4,1], gap='small', vertical_alignment='center')
                label_col.markdown(f'<div class="kpi-label">{label}</div>', unsafe_allow_html=True)
                with help_col:
                    with st.popover('?', use_container_width=True):
                        st.markdown(help_text)
                st.markdown(f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div>{badge}',unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div>{badge}',unsafe_allow_html=True)

def heading(title,note):
    st.markdown(f'<div class="chart-title">{title}</div><div class="chart-note">{note}</div>',unsafe_allow_html=True)

def bars(d,key,baseline,height=270):
    a=summarize(d,key).sort_values('Rate',ascending=True)
    colors=[GREY]*(len(a)-1)+[BLUE]
    fig=go.Figure(go.Bar(x=a.Rate,y=a[key],orientation='h',marker_color=colors,text=[f'{r:.1%}' for r in a.Rate],textposition='outside',cliponaxis=False,customdata=a[['Customers','Churned']].values,hovertemplate='%{y}<br>Churn: %{x:.1%}<br>%{customdata[1]:,} of %{customdata[0]:,} customers<extra></extra>'))
    fig.add_vline(x=baseline,line_dash='dot',line_color='#777777')
    fig.update_layout(height=height,margin=dict(l=5,r=35,t=18,b=15),paper_bgcolor='white',plot_bgcolor='white',font=dict(family='Inter, Arial, sans-serif',color=INK,size=12),showlegend=False,bargap=.4,xaxis=dict(range=[0,1.15],tickvals=[0,.2,.4,.6,.8,1],tickformat='.0%',gridcolor='#ecebe6',zeroline=False),yaxis=dict(type='category',automargin=True))
    return fig,a.iloc[-1]

def show(fig):
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False,'responsive':True},theme=None)

def main():
    full, metrics=load_data(); base=full.churn.mean()
    st.title('Why are our bank customers leaving?')
    st.caption('Customer churn review for the banking leadership team')
    f1,f2,f3,f4=st.columns([1.2,1.2,1.3,1])
    countries=f1.multiselect('Country',sorted(full.country.unique()),placeholder='All countries')
    activity=f2.multiselect('Membership activity',['Active','Inactive'],placeholder='All activity groups')
    products=f3.multiselect('Number of products',[1,2,3,4],placeholder='All product counts')
    target=f4.number_input('Churn target (%)',min_value=0.1,max_value=100.0,value=15.0,step=.5)/100
    d=full.copy()
    if countries: d=d[d.country.isin(countries)]
    if activity: d=d[d.Activity.isin(activity)]
    if products: d=d[d.products_number.isin(products)]
    if d.empty: st.warning('No customers match these filters. Change the selection.'); return
    n=len(d); left=int(d.churn.sum()); rate=left/n; retained=n-left; bal=d.loc[d.churn.eq(1),'balance'].sum(); totalbal=d.balance.sum()
    threshold=st.slider("High-risk threshold (%)", min_value=0, max_value=100, value=60, step=1, key="risk_threshold")/100
    eligible=d[d.churn.eq(0)].copy()
    high=eligible[eligible.Risk.gt(threshold)]
    cols=st.columns(5)
    kpi(cols[0],'Total customers',f'{n:,}',f'{n/len(full):.1%} of full dataset')
    kpi(cols[1],'Churn rate',f'{rate:.2%}',f'Target {target:.1%} · {100*(rate-base):+.2f} pp vs overall',status(rate,target))
    kpi(cols[2],'Churned customers',f'{left:,}',f'{left/int(full.churn.sum()):.1%} of all observed exits')
    kpi(cols[3],'High-risk customers',f'{len(high):,}',f'Risk > {threshold:.0%} · {len(high)/len(eligible):.1%} of retained' if len(eligible) else 'No retained customers',help_text='Retained customers whose out-of-fold estimated churn probability exceeds the selected threshold. This is a retrospective model score, not a validated future forecast.')
    kpi(cols[4],'Churned balance',f'{bal/1e6:,.2f}M',f'{bal/totalbal:.1%} of selected balance' if totalbal else 'No recorded balance',help_text='Total recorded account balance of customers who churned in the selected dataset. M means million. The source does not specify a currency. This is not lost revenue, actual financial loss or a prediction.')
    with st.container(border=True):
        metric=st.radio('Country chart metric',['Churn rate','Churned customers','Churned balance'],horizontal=True,key='country_metric')
        if metric=='Churn rate':
            fig,top=bars(d,'country',base,260)
            heading(f'{top.country} has the highest observed churn: {top.Rate:.1%}',f'Churn rate by country · {int(top.Churned):,} of {int(top.Customers):,} customers in the leading group · Dotted line: full-dataset rate {base:.1%}')
        elif metric=='Churned customers':
            a=summarize(d,'country').sort_values('Churned',ascending=True)
            top=a.iloc[-1]
            fig=go.Figure(go.Bar(x=a.Churned,y=a.country,orientation='h',marker_color=[GREY]*(len(a)-1)+[BLUE],text=[f'{v:,}' for v in a.Churned],textposition='outside',cliponaxis=False,customdata=a[['Customers','Rate']].values,hovertemplate='%{y}<br>Churned: %{x:,}<br>Customers: %{customdata[0]:,.0f}<br>Churn rate: %{customdata[1]:.1%}<extra></extra>'))
            fig.update_layout(height=260,margin=dict(l=5,r=45,t=18,b=15),paper_bgcolor='white',plot_bgcolor='white',font=dict(family='Inter, Arial, sans-serif',color=INK,size=12),showlegend=False,bargap=.4,xaxis=dict(range=[0,max(1,float(a.Churned.max())*1.2)],tickformat=',d',gridcolor='#ecebe6',zeroline=False,title='Churned customers'),yaxis=dict(type='category',automargin=True))
            heading(f'{top.country} has the most churned customers: {int(top.Churned):,}',f'Number of churned customers by country · Leading group churn rate: {top.Rate:.1%}')
        else:
            a=summarize(d,'country')
            b=d.loc[d.churn.eq(1)].groupby('country').balance.sum()
            a['Balance']=a.country.map(b).fillna(0)
            a=a.sort_values('Balance'); top=a.iloc[-1]
            heading(f'{top.country} has the highest churned balance: {top.Balance/1e6:,.2f}M','Recorded balance of churned customers by country · Currency unspecified')
            fig=go.Figure(go.Bar(x=a.Balance,y=a.country,orientation='h',marker_color=[GREY]*(len(a)-1)+[BLUE],text=[f'{v/1e6:,.2f}M' for v in a.Balance],textposition='outside',cliponaxis=False,customdata=a[['Churned','Customers']].values,hovertemplate='%{y}<br>Balance: %{x:,.2f}<br>Churned: %{customdata[0]:,.0f}<extra></extra>'))
            fig.update_layout(height=260,margin=dict(l=5,r=65,t=18,b=15),paper_bgcolor='white',plot_bgcolor='white',font=dict(color=INK,size=12),showlegend=False,bargap=.4,xaxis=dict(range=[0,max(1,float(a.Balance.max())*1.25)],tickformat='~s',gridcolor='#ecebe6',title='Churned balance (currency unspecified)'),yaxis=dict(type='category',automargin=True))
        show(fig)
    c1,c2=st.columns(2)
    with c1:
        with st.container(border=True):
            fig,top=bars(d,'Activity',base)
            a=summarize(d,'Activity').set_index('Activity').Rate
            title=f'{top.Activity} members have {top.Rate:.1%} churn'
            if len(a)==2 and a['Active']>0 and a['Inactive']>=a['Active']: title=f'Inactive members churn {a["Inactive"]/a["Active"]:.2f}x as often'
            heading(title,'Churn rate by membership activity · Hover for counts')
            show(fig)
    with c2:
        with st.container(border=True):
            fig,top=bars(d,'Products',base)
            low=summarize(d,'Products').sort_values('Rate').iloc[0]
            heading(f'{low.Products.capitalize()} has the lowest churn: {low.Rate:.1%}',f'Churn rate by product count · Highest group: {int(top.Customers):,} customers')
            show(fig)
    with st.container(border=True):
        group_count=st.slider('Number of age groups',min_value=2,max_value=20,value=6,key='age_group_count')
        a=age_summary(d,full,group_count)
        observed=a[a.Customers.gt(0)]
        top=observed.loc[observed.Rate.idxmax()]
        ties=observed[observed.Rate.eq(top.Rate)]
        title=f'Age {top.AgeGroup} has the highest churn: {top.Rate:.1%}'
        if len(ties)>1:
            title=f'Age {top.AgeGroup} ties for highest churn: {top.Rate:.1%}'
        heading(title,f'Churn rate by age group · {group_count} age bands · {int(top.Churned):,} of {int(top.Customers):,} customers in the highlighted group')
        fig=go.Figure(go.Bar(x=a.AgeGroup,y=a.Rate,marker_color=[BLUE if i in ties.index else GREY for i in a.index],text=[f'{r:.1%}' if pd.notna(r) else 'N/A' for r in a.Rate],textposition='outside',cliponaxis=False,customdata=a[['Customers','Churned']].values,hovertemplate='Age %{x}<br>Churn rate: %{y:.1%}<br>%{customdata[1]:,.0f} of %{customdata[0]:,.0f} customers<extra></extra>'))
        fig.add_hline(y=base,line_dash='dot',line_color='#777777')
        fig.update_layout(height=320,showlegend=False,paper_bgcolor='white',plot_bgcolor='white',margin=dict(l=95,r=25,t=20,b=45),font=dict(color=INK,size=12),bargap=.3,xaxis=dict(title='Age group (years)',type='category',categoryorder='array',categoryarray=a.AgeGroup.tolist(),tickangle=-45 if group_count>12 else 0,automargin=True),yaxis=dict(title='Churn rate',title_standoff=18,automargin=True,range=[0,1.15],tickvals=[0,.2,.4,.6,.8,1],tickformat='.0%',gridcolor='#ecebe6'))
        show(fig)
        st.caption('Dotted line: full-dataset churn rate. Empty age groups have no rate. Small groups may have unstable rates.')
    with st.container(border=True):
        heading(f'{len(high):,} retained customers exceed {threshold:.0%} estimated churn risk', 'Risk monitoring · Distribution of out-of-fold churn probabilities among retained customers')
        if eligible.empty:
            st.info('No retained customers in the selected scope.')
        else:
            # Split the histogram at the exact threshold so highlighted counts match the KPI.
            edges=np.unique(np.r_[np.linspace(0,1,11),threshold])
            low=eligible.loc[eligible.Risk.le(threshold),'Risk']; elevated=high.Risk
            fig=go.Figure()
            for values,color,name in [(low,GREY,'At or below threshold'),(elevated,BLUE,'Above threshold')]:
                counts,_=np.histogram(values,bins=edges)
                fig.add_bar(x=(edges[:-1]+edges[1:])/2,y=counts,width=np.diff(edges)*.94,marker_color=color,name=name,customdata=np.column_stack([edges[:-1],edges[1:]]),hovertemplate='Risk band: %{customdata[0]:.1%}–%{customdata[1]:.1%}<br>Customers: %{y:,}<extra></extra>')
            fig.add_vline(x=threshold,line_dash='dash',line_color='#555',annotation_text=f'Threshold {threshold:.0%}')
            fig.update_layout(barmode='stack',height=330,paper_bgcolor='white',plot_bgcolor='white',margin=dict(l=105,r=25,t=35,b=50),font=dict(color=INK,size=12),legend=dict(orientation='h',y=-.25),xaxis=dict(title='Estimated churn probability',range=[0,1],tickformat='.0%',automargin=True),yaxis=dict(title='Retained customers',title_standoff=18,automargin=True,rangemode='tozero',gridcolor='#ecebe6'))
            show(fig)
            st.caption(f'{len(high)/len(eligible):.1%} of {len(eligible):,} retained customers exceed the selected threshold. Model scores are retrospective, not verified future probabilities.')
        with st.expander('Risk model methodology and validation'):
            st.write(f'Five-fold stratified out-of-fold gradient boosting · ROC AUC: {metrics["auc"]:.3f} · Brier score: {metrics["brier"]:.3f} (lower is better).')
            st.write('Features: credit score, age, tenure, balance, product count, credit card, activity and estimated salary. Customer ID, gender, country and churn label are excluded from predictors. Each score is generated by a model that did not train on that customer. No dates or external validation are available; scores are not calibrated or validated for future use. Review potential bias before operational use.')
    with st.container(border=True):
        heading('Segments to investigate first','Country × membership activity × product count · Highest observed churn first')
        t1,t2=st.columns(2)
        minimum=t1.number_input('Minimum customers per segment',min_value=1,max_value=1000,value=30,step=5)
        state_filter=t2.selectbox('Segment status',['All statuses','Action needed','Watch','On track'])
        table=summarize(d,['country','Activity','Products']); table=table[table.Customers>=minimum].copy()
        table['Status']=table.Rate.map(lambda x:status(x,target)[0]); table['Gap vs target (pp)']=100*(table.Rate-target)
        if state_filter!='All statuses':table=table[table.Status.eq(state_filter)]
        table=table.sort_values(['Rate','Customers'],ascending=False).rename(columns={'country':'Country','Rate':'Churn rate'})
        st.caption(f'{len(table)} eligible segments · Showing up to 10 · Status uses the selected target')
        def color_status(v):
            p={'Action needed':('#b42323','#fbe3e3'),'Watch':('#7a5000','#fbefd2'),'On track':('#0a6e0a','#e3f2e3')}[v];return f'color:{p[0]};background-color:{p[1]};font-weight:bold'
        if table.empty: st.info('No segments meet the selected criteria.')
        else: st.dataframe(table.head(10).style.format({'Churn rate':'{:.1%}','Gap vs target (pp)':'{:+.1f}'}).map(color_status,subset=['Status']),hide_index=True,use_container_width=True)
        st.download_button('Download eligible segments (CSV)',table.to_csv(index=False).encode(),'churn_segments.csv','text/csv')
    with st.expander('Metric definitions, methodology and limitations'):
        st.markdown('''- **Churn rate:** customers with churn = 1 / all selected customers. Retention rate = 1 − churn rate.
- **Balance:** sum of recorded balances for churned customers, not lost revenue or forecast financial loss. Currency is unspecified in the source.
- **Benchmark:** full-dataset observed churn rate; the editable 15% target is an illustrative planning assumption. On track ≤ target; Watch > target and ≤ 125% of target; Action needed > 125% of target.
- **Scope:** no dates or observation window are supplied; rates are not annual or monthly. No time trends, revenue or CLV are inferred. Risk scores are retrospective estimates, not validated future predictions.
- **Interpretation:** associations are descriptive, not causal. Segment sizes matter; validate findings before allocating retention budget. No customer identifiers are exposed.
- **Data quality:** 10,000 rows, 12 original columns, no missing values and unique customer IDs in the supplied dataset.''')
    st.caption('Executive retention review · Python / pandas / Plotly / Streamlit · Descriptive analytics and exploratory churn risk model')

if __name__=='__main__': main()
