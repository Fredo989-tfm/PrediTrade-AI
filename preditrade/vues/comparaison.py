"""Page « Comparaison »."""
import streamlit as st

from preditrade.analyse import indicateurs, prediscore
from preditrade.config import ASSETS
from preditrade.marche import charger_donnees


def afficher():
    st.title("Comparaison"); c1,c2=st.columns(2)
    with c1: cat1=st.selectbox("Cat 1",list(ASSETS.keys()),key="c1"); a1=st.selectbox("Actif 1",list(ASSETS[cat1].keys()),key="a1")
    with c2: cat2=st.selectbox("Cat 2",list(ASSETS.keys()),key="c2"); a2=st.selectbox("Actif 2",list(ASSETS[cat2].keys()),key="a2")
    if st.button("Comparer",type="primary",use_container_width=True):
        df1=charger_donnees(ASSETS[cat1][a1],cat1); df2=charger_donnees(ASSETS[cat2][a2],cat2)
        s1,sig1,_=prediscore(indicateurs(df1)); s2,sig2,_=prediscore(indicateurs(df2))
        st.metric(a1,f"{s1}/100",sig1); st.metric(a2,f"{s2}/100",sig2)
