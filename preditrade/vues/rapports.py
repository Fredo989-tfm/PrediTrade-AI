"""Page « Rapports »."""
import streamlit as st
import pandas as pd


def afficher():
    st.title("Rapports")
    if st.session_state.history: df=pd.DataFrame(st.session_state.history); st.dataframe(df); st.download_button("CSV",df.to_csv(index=False),"rapport.csv")
    else: st.info("Aucune donnée")
