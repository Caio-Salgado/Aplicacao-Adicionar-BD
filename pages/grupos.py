import streamlit as st
import pandas as pd
import pyodbc
import streamlit.components.v1 as components
st.set_page_config(page_title="Grupos de Cabos", layout="wide")

'''if st.session_state.get("authentication_status") != True:
    st.warning("Faça login para acessar.")
    st.stop()'''


PAGE = "grupos"



TABLE = "dbo.Grupo_Cabos"
COL_KEY  = "Cod_Produto"
COL_DESC = "Descricao_Item"
COL_GRUPO = "Nome_Grupo"

def k(name: str) -> str:
    return f"{PAGE}_{name}"

GRID_KEY = k("grid_flags")
EDITOR_KEY = k("grid_editor")

STATE_EDIT_KEY = k("edit_key")
STATE_CONFIRM_DEL = k("confirm_delete_key")
STATE_FOCUS_KEY = k("focus_key")
STATE_SCROLL_TARGET = k("scroll_target")

FORM_COD  = k("form_cod")
FORM_DESC = k("form_desc")
FORM_GRUPO = k("form_grupo")

def get_conn():
    return pyodbc.connect(
        "DRIVER={SQL Server};"
        "SERVER=192.168.1.3;"
        "DATABASE=SGLWINBD_PRD;"
        "UID=eng_grupo_pesos;"
        "PWD=Pvgdd$S1tu8812;"
        "Encrypt=no;"
        "TrustServerCertificate=yes;"
    )

@st.cache_data(ttl=30)
def load_table(tabela_grupos:str=TABLE):
    with get_conn() as conn:
        return pd.read_sql(f"SELECT * FROM {tabela_grupos}", conn)

def insert_row(cod, desc, grupo):
    with get_conn() as conn:
        cur = conn.cursor()
        q = f"""
        INSERT INTO {TABLE} ([{COL_KEY}], [{COL_DESC}], [{COL_GRUPO}])
        VALUES (?, ?, ?)
        """
        cur.execute(q, (cod, desc, grupo))
        conn.commit()
        return cur.rowcount

def update_row(cod_original, cod, desc, grupo):
    with get_conn() as conn:
        cur = conn.cursor()
        q = f"""
        UPDATE {TABLE}
        SET [{COL_KEY}] = ?, [{COL_DESC}] = ?, [{COL_GRUPO}] = ?
        WHERE [{COL_KEY}] = ?
        """
        cur.execute(q, (cod, desc, grupo, cod_original))
        conn.commit()
        return cur.rowcount

def delete_row(cod):
    with get_conn() as conn:
        cur = conn.cursor()
        q = f"DELETE FROM {TABLE} WHERE [{COL_KEY}] = ?"
        cur.execute(q, (cod,))
        conn.commit()
        return cur.rowcount

def scroll_to(anchor_id: str):
    components.html(
        f"""
        <script>
          const el = window.parent.document.getElementById("{anchor_id}");
          if (el) el.scrollIntoView({{behavior: "smooth", block: "start"}});
        </script>
        """,
        height=0,
    )

def init_form_defaults():
    defaults = {FORM_COD: "", FORM_DESC: "", FORM_GRUPO: ""}
    for kk, vv in defaults.items():
        if kk not in st.session_state:
            st.session_state[kk] = vv

def clear_form_keys():
    for kk in [FORM_COD, FORM_DESC, FORM_GRUPO]:
        if kk in st.session_state:
            del st.session_state[kk]

def clear_grid_flags():
    if GRID_KEY in st.session_state and isinstance(st.session_state[GRID_KEY], pd.DataFrame):
        g = st.session_state[GRID_KEY].copy()
        for col in ["Editar", "Deletar"]:
            if col in g.columns:
                g[col] = False
        st.session_state[GRID_KEY] = g

def uncheck_delete_for(row_key):
    if GRID_KEY in st.session_state and isinstance(st.session_state[GRID_KEY], pd.DataFrame):
        g = st.session_state[GRID_KEY].copy()
        if row_key in g.index and "Deletar" in g.columns:
            g.loc[row_key, "Deletar"] = False
        st.session_state[GRID_KEY] = g

def exit_edit_mode(focus_key=None):
    st.session_state[STATE_EDIT_KEY] = None
    clear_form_keys()
    clear_grid_flags()
    if focus_key is not None:
        st.session_state[STATE_FOCUS_KEY] = focus_key
    st.session_state[STATE_SCROLL_TARGET] = "table-anchor"

for kk, vv in [
    (STATE_EDIT_KEY, None),
    (STATE_CONFIRM_DEL, None),
    (STATE_FOCUS_KEY, None),
    (STATE_SCROLL_TARGET, None),
]:
    if kk not in st.session_state:
        st.session_state[kk] = vv

st.title("Cadastro / Edição - Grupos de Cabos")

df = load_table(TABLE)

if COL_KEY not in df.columns:
    st.error(f"Não encontrei '{COL_KEY}'. Colunas: {list(df.columns)}")
    st.stop()

base = df.copy().set_index(COL_KEY, drop=False)

wanted = [COL_KEY, COL_DESC, COL_GRUPO]
ordered_cols = [c for c in wanted if c in base.columns]
remaining_cols = [c for c in base.columns if c not in ordered_cols]
base = base[ordered_cols + remaining_cols]

if GRID_KEY not in st.session_state or not isinstance(st.session_state[GRID_KEY], pd.DataFrame):
    grid_flags = pd.DataFrame(index=base.index)
    grid_flags["Editar"] = False
    grid_flags["Deletar"] = False
    st.session_state[GRID_KEY] = grid_flags
else:
    grid_flags = st.session_state[GRID_KEY].reindex(base.index, fill_value=False)
    for col in ["Editar", "Deletar"]:
        if col not in grid_flags.columns:
            grid_flags[col] = False
    st.session_state[GRID_KEY] = grid_flags

df_view = base.join(st.session_state[GRID_KEY][["Editar", "Deletar"]], how="left")
df_view["Editar"] = df_view["Editar"].fillna(False)
df_view["Deletar"] = df_view["Deletar"].fillna(False)

focus = st.session_state[STATE_FOCUS_KEY]
if focus is not None and focus in df_view.index:
    df_view = pd.concat([df_view.loc[[focus]], df_view.drop(index=focus)], axis=0)

st.markdown('<div id="table-anchor"></div>', unsafe_allow_html=True)
st.subheader("Tabela (view com ações)")

edited_view = st.data_editor(
    df_view,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Editar": st.column_config.CheckboxColumn("Editar"),
        "Deletar": st.column_config.CheckboxColumn("Deletar"),
    },
    disabled=[c for c in df_view.columns if c not in ["Editar", "Deletar"]],
    key=EDITOR_KEY,
)

new_flags = edited_view[["Editar", "Deletar"]].copy()
st.session_state[GRID_KEY] = new_flags

edit_marked = new_flags.index[new_flags["Editar"] == True].tolist()
del_marked  = new_flags.index[new_flags["Deletar"] == True].tolist()

edit_mode = st.session_state[STATE_EDIT_KEY] is not None

if edit_mode:
    still = (len(edit_marked) == 1 and edit_marked[0] == st.session_state[STATE_EDIT_KEY])
    if not still:
        old = st.session_state[STATE_EDIT_KEY]
        exit_edit_mode(focus_key=old)
        st.rerun()

if not edit_mode and edit_marked:
    row_key = edit_marked[0]
    row = base.loc[row_key]

    clear_form_keys()
    st.session_state[STATE_EDIT_KEY] = row_key
    st.session_state[FORM_COD] = str(row.get(COL_KEY))
    st.session_state[FORM_DESC] = "" if pd.isna(row.get(COL_DESC)) else str(row.get(COL_DESC))
    st.session_state[FORM_GRUPO] = "" if pd.isna(row.get(COL_GRUPO)) else str(row.get(COL_GRUPO))

    st.session_state[STATE_SCROLL_TARGET] = "form-anchor"
    st.rerun()

if del_marked and st.session_state[STATE_CONFIRM_DEL] is None:
    st.session_state[STATE_CONFIRM_DEL] = del_marked[0]
    st.session_state[STATE_SCROLL_TARGET] = "delete-anchor"
    st.rerun()

st.divider()

st.markdown('<div id="form-anchor"></div>', unsafe_allow_html=True)
init_form_defaults()

st.subheader("Editar item" if st.session_state[STATE_EDIT_KEY] is not None else "Adicionar item")

c1, c2, c3 = st.columns([1.2, 2.0, 1.2])

with c1:
    cod = st.text_input("Código do Produto", key=FORM_COD)
with c2:
    desc = st.text_input("Descrição", key=FORM_DESC)
with c3:
    grupo = st.text_input("Nome do Grupo", key=FORM_GRUPO)

b1, b2 = st.columns([1, 1])

if b1.button("Salvar", type="primary", key=k("btn_save")):
    if not cod or not desc or not grupo:
        st.warning("Preencha todos os campos.")
    else:
        try:
            if st.session_state[STATE_EDIT_KEY] is not None:
                original = st.session_state[STATE_EDIT_KEY]
                update_row(original, cod, desc, grupo)
                st.success("Edição salva.")
                exit_edit_mode(focus_key=cod)
            else:
                insert_row(cod, desc, grupo)
                st.success("Item adicionado.")
                clear_form_keys()
                clear_grid_flags()
                st.session_state[STATE_FOCUS_KEY] = cod
                st.session_state[STATE_SCROLL_TARGET] = "table-anchor"

            st.cache_data.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Erro ao salvar: {e}")

if st.session_state[STATE_EDIT_KEY] is not None:
    if b2.button("Cancelar", key=k("btn_edit_cancel")):
        old = st.session_state[STATE_EDIT_KEY]
        exit_edit_mode(focus_key=old)
        st.rerun()

st.markdown('<div id="delete-anchor"></div>', unsafe_allow_html=True)

if st.session_state[STATE_CONFIRM_DEL] is not None:
    row_key = st.session_state[STATE_CONFIRM_DEL]
    box = st.container(border=True)
    with box:
        st.markdown(f"### Tem certeza que deseja deletar **{row_key}**?")
        d1, d2 = st.columns(2)

        if d1.button("Sim", type="primary", key=k("btn_delete_yes")):
            try:
                delete_row(row_key)
                st.session_state[STATE_CONFIRM_DEL] = None
                uncheck_delete_for(row_key)
                st.cache_data.clear()
                st.session_state[STATE_SCROLL_TARGET] = "table-anchor"
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao deletar: {e}")

        if d2.button("Cancelar", key=k("btn_delete_cancel")):
            st.session_state[STATE_CONFIRM_DEL] = None
            uncheck_delete_for(row_key)
            st.session_state[STATE_FOCUS_KEY] = row_key
            st.session_state[STATE_SCROLL_TARGET] = "table-anchor"
            st.rerun()

if st.session_state[STATE_SCROLL_TARGET]:
    scroll_to(st.session_state[STATE_SCROLL_TARGET])
    st.session_state[STATE_SCROLL_TARGET] = None
