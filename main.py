import streamlit as st
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime

from src import api_client
from src.session_manager import process_session_context
from src.session_store import list_all_session_ids,save_file,load_file,delete_file
from src.ui import render_chat
from src.logger import logger


st.title("AI partner")
st.logo("assets/2.jpg") 
def make_new_sid():#生成会话标识
    return datetime.now().strftime("%Y-%m-%d-%H-%M-%S")

#初始化聊天信息---------------------
def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []

    #昵称
    if "nick_name" not in st.session_state:
        st.session_state.nick_name = "小可爱"

    #性格
    if "nature" not in st.session_state:
        st.session_state.nature = "活泼开朗"

    if "datetime_id" not in st.session_state:
        st.session_state.datetime_id = make_new_sid()
    #
    if "summary" not in st.session_state:
        st.session_state.summary = ""

    if "uploader_key" not in st.session_state:
        st.session_state.uploader_key = "upload_0"

    if "uploaded_file_md5" not in st.session_state:
        #{md5值：文件名}
        st.session_state.uploaded_file_md5 = {}
init_state()

#胶水----------------------------------------------
def save_session_data():
       sid = st.session_state.datetime_id
       #构建新的会话对象
       session_data = {
            "nick_name": st.session_state.nick_name,
            "nature": st.session_state.nature,
            "session_id": st.session_state.datetime_id,
            "messages": st.session_state.messages,
            "summary":st.session_state.get("summary","")
        }
       save_file(sid,session_data)

def load_session(sid:str):
    data = load_file(sid)
    if data is None:
        st.error("加载会话失败！")
        return
    st.session_state.messages = data["messages"]
    st.session_state.nick_name = data["nick_name"]
    st.session_state.nature = data["nature"]
    st.session_state.datetime_id = sid
    st.session_state["summary"] = data.get("summary","")
        
def delete_session(sid:str):
    success = delete_file(sid)
    if not success:
        st.error("删除会话失败！")
        return
    if sid == st.session_state.datetime_id:
        st.session_state.messages = []
        st.session_state.summary = ""
        st.session_state.datetime_id = make_new_sid()

 
#主入口---------------------
def main():
    st.set_page_config(
               page_title="AI partner",
               page_icon="🌸",
               #布局
               layout="wide",#铺满整个屏幕
               initial_sidebar_state="expanded",#控制侧边栏的状态
               menu_items={}
            )
    init_state()
     
    session_list = list_all_session_ids()


#侧边栏-with:streamlit中上下文管理器----------------------
with st.sidebar:
    #会话信息
    st.subheader("会话管理")
    #新建会话
    if st.button("新建会话",width="stretch",icon="🖌️"): #按钮
        #保存当前会话信息
        save_session_data()

        #创建新会话
        if st.session_state.messages: #判断是否有会话信息,会话是否为空
            st.session_state.messages = []
            st.session_state.datetime_id = make_new_sid()
            save_session_data()
            st.rerun()#重新运行当前页面
 #会话历史
    st.text("会话历史")
    session_list = list_all_session_ids()
    for session_id in session_list: #遍历会话列表
        col1,col2 =st.columns([4,1])
        with col1:
            #三元运算符-> a if 条件 else b

            if st.button(session_id,width="stretch",icon="📄",key=f"load_{session_id}",type="primary" if session_id == st.session_state.datetime_id else "secondary"):
                load_session(session_id)                                                
                st.rerun()
        with col2:  
            if st.button("",width="stretch",icon="❌️",key=f"delete_{session_id}"):
                delete_session(session_id)
                st.rerun()
   
with st.sidebar:
    st.subheader("📚️RAG知识库")
    
    chunk_size = st.slider("分块大小",min_value=200,max_value=1000,value=500,step=100)
    overlap = st.slider("重叠长度",min_value=20,max_value=200,value=100,step=10)
    uploaded_file = st.file_uploader("上传文档",
                                     type=["txt","pdf"],
                                     key=st.session_state.uploader_key
    )
    if uploaded_file: 
        if st.button("上传并入库"):
            logger.info(f"开始上传文件：{uploaded_file.name}")
            with st.spinner("正在处理..."):
                result = api_client.upload_file(
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    chunk_size,
                    overlap,
                )
                if result.get("code") == 0:
                    d = result["data"]
                    st.success(f"上传成功，本次{d['chunk_count']}块,当前共{d['total_chunks']}块")
                    logger.info(f"上传成功，共{d['chunk_count']}块")
                elif result.get("code") == 40901:
                    st.warning(result["msg"])
                else:
                    st.error(result.get("msg","上传失败"))
                    logger.error(f"上传失败：{result.get('msg','上传失败')}")
    st.info("""
    ⚠️PDF注意：仅【文字版PDF】可用.扫描件、图片型PDF无法解析内容
    ❌不支持：Word、Excel、图片、压缩包
         """)
    if st.button("清空知识库"):
        result = api_client.clear_kb()
        if result.get("code") == 0:
            import uuid
            st.session_state.uploader_key = f"upload_{uuid.uuid4()}"
            st.session_state.uploaded_file_md5.clear()
            st.warning("知识库已清空")
            st.rerun()
        else:
            st.error(result.get("msg","清空知识库失败"))
            logger.error(f"清空知识库失败：{result.get('msg','清空知识库失败')}")
#分割线
    st.divider()
    st.subheader("角色设定")
    nick_name = st.text_input("昵称",placeholder="请输入partner的昵称",value=st.session_state.nick_name)
    if nick_name: 
        st.session_state.nick_name = nick_name
    nature = st.text_area("性格",height=100,placeholder="请输入partner性格",value=st.session_state.nature)
    if nature: 
        st.session_state.nature = nature


#渲染聊天-------------------placeholder="请输入.....
render_chat(st.session_state.messages,st.session_state.summary)
user_input = st.chat_input("请输入.....",key="user_input")
if user_input:
    logger.info(f"用户提问：{user_input}")

    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"),st.spinner("思考中..."):
        placeholder = st.empty() 
        full_reply = ""
        history = list(st.session_state.messages)

        for event,data in api_client.chat_stream(
            user_query=user_input,
            messages=history,
            nick_name=st.session_state.nick_name,
            nature=st.session_state.nature,
            summary=st.session_state.summary,
        ):
            if event == "token":
                full_reply+=data["text"]
                placeholder.markdown(full_reply)
            elif event == "warning":
                st.warning(data["msg"])
            elif event == "error":
                st.error(data["msg"])
                if not full_reply:
                    full_reply = f"【提示：{data['msg']}】"
                break
        #结束，一次性写入两条
        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.messages.append({"role": "assistant", "content": full_reply})
        new_msg,new_sum = process_session_context(st.session_state.messages,st.session_state.summary)
        st.session_state.messages = new_msg
        st.session_state.summary = new_sum
        save_session_data()

if __name__ == "__main__":
    main()