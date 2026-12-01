import streamlit as st
import pandas as pd
import requests
import time
from datetime import datetime
from zoneinfo import ZoneInfo

# पेज सेटअप
st.set_page_config(
    page_title="Ramesh Chola AI - EMI Reminder Agent",
    page_icon="📞",
    layout="wide"
)

# भारतीय समय (IST) चेक करने का फंक्शन (RBI Guidelines: 8 AM to 7 PM)
def check_rbi_calling_hours():
    ist_now = datetime.now(ZoneInfo("Asia/Kolkata"))
    current_hour = ist_now.hour
    is_allowed = 8 <= current_hour < 19
    return is_allowed, ist_now.strftime("%I:%M %p IST")

# मोबाइल नंबर को +91 फॉर्मेट में बदलना
def format_indian_number(phone):
    phone_str = str(phone).strip().replace(" ", "").replace("-", "")
    if phone_str.endswith(".0"):
        phone_str = phone_str[:-2]
    if not phone_str.startswith("+"):
        if len(phone_str) == 10:
            return "+91" + phone_str
        elif phone_str.startswith("91") and len(phone_str) == 12:
            return "+" + phone_str
    return phone_str

# Bolna.ai API के ज़रिए असली कॉल लगाने का फंक्शन
def trigger_bolna_call(api_key, agent_id, phone, customer_name, emi_amount, due_date, loan_type):
    url = "https://api.bolna.dev/call"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "agent_id": agent_id,
        "recipient_phone_number": phone,
        "user_data": {
            "customer_name": str(customer_name),
            "emi_amount": str(emi_amount),
            "due_date": str(due_date),
            "loan_type": str(loan_type)
        }
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        if response.status_code in [200, 201]:
            data = response.json()
            return "Call Initiated", data.get("call_id", "Success")
        else:
            return "Failed", f"Error {response.status_code}: {response.text[:80]}"
    except Exception as e:
        return "Error", str(e)

# ---------------- साइडबार (Settings & Compliance) ----------------
with st.sidebar:
    st.header("⚙️ एजेंट सेटिंग्स")
    
    mode = st.radio(
        "कॉलिंग मोड चुनें:",
        ["🧪 Demo Mode (फ्री टेस्टिंग)", "🚀 Live Mode (Bolna.ai API)"]
    )
    
    api_key = ""
    agent_id = ""
    
    if "Live Mode" in mode:
        api_key = st.text_input("Bolna API Key", type="password", placeholder="bn-xxxxxxxxxxxx")
        agent_id = st.text_input("Bolna Agent ID", placeholder="agent-xxxxxxxx")
        st.caption("नोट: ये दोनों आपको Bolna.ai डैशबोर्ड से मिलेंगे।")
    
    st.divider()
    
    # RBI टाइम लॉक स्टेटस
    rbi_allowed, current_ist_time = check_rbi_calling_hours()
    st.subheader("🛡️ RBI टाइम लॉक")
    st.write(f"वर्तमान समय: **{current_ist_time}**")
    
    if rbi_allowed:
        st.success("✅ कॉलिंग का समय चालू है (8 AM - 7 PM)")
    else:
        st.error("⛔ कॉलिंग का समय बंद है (RBI नियम: केवल 8 AM - 7 PM)")
    
    call_delay = st.slider("दो कॉल के बीच का गैप (सेकंड)", min_value=2, max_value=30, value=5)

# ---------------- मुख्य डैशबोर्ड ----------------
st.title("📞 Chola AI - EMI Reminder Control Panel")
st.markdown("**Ramesh Recovery Assistant** — ऑटोमेटिक कस्टमर कॉलिंग और रिपोर्टिंग सिस्टम")

# सैंपल CSV डाउनलोड करने की सुविधा
sample_data = pd.DataFrame({
    "Customer_Name": ["Vikram Singh", "Suresh Kumar", "Mahesh Sharma"],
    "Phone": ["9876543210", "9876543211", "9876543212"],
    "EMI_Amount": [4500, 8200, 12500],
    "Due_Date": ["05-Dec-2026", "06-Dec-2026", "07-Dec-2026"],
    "Loan_Type": ["Two Wheeler", "Vehicle Loan", "Commercial Vehicle"]
})

col1, col2 = st.columns([2, 1])
with col1:
    uploaded_file = st.file_uploader("📂 कस्टमर लिस्ट अपलोड करें (CSV या Excel)", type=["csv", "xlsx"])
with col2:
    st.write("लिस्ट का सही फॉर्मेट यहाँ से डाउनलोड करें:")
    st.download_button(
        label="📥 सैंपल CSV डाउनलोड करें",
        data=sample_data.to_csv(index=False).encode("utf-8"),
        file_name="sample_customers.csv",
        mime="text/csv"
    )

# डेटा प्रोसेसिंग और कॉलिंग सेक्शन
if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
            
        required_cols = ["Customer_Name", "Phone", "EMI_Amount", "Due_Date", "Loan_Type"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            st.error(f"❌ आपकी फाइल में ये कॉलम नहीं हैं: {', '.join(missing_cols)}। कृपया सैंपल CSV का फॉर्मेट इस्तेमाल करें।")
        else:
            st.success(f"✅ कुल **{len(df)}** कस्टमर्स लोड हो गए हैं।")
            
            # डैशबोर्ड मैट्रिक्स
            m1, m2, m3 = st.columns(3)
            m1.metric("कुल कस्टमर", len(df))
            m2.metric("कुल बकाया EMI", f"₹{df['EMI_Amount'].sum():,}")
            m3.metric("सिलेक्टेड मोड", "Live" if "Live Mode" in mode else "Demo")
            
            st.dataframe(df, use_container_width=True)
            
            st.divider()
            
            # कॉल शुरू करने का बटन
            start_btn = st.button("🚀 ऑटोमेटिक कॉलिंग शुरू करें", type="primary", use_container_width=True)
            
            if start_btn:
                if "Live Mode" in mode and not rbi_allowed:
                    st.error("⛔ RBI नियमों के अनुसार शाम 7 बजे से सुबह 8 बजे के बीच Live कॉल नहीं किए जा सकते।")
                elif "Live Mode" in mode and (not api_key or not agent_id):
                    st.warning("⚠️ कृपया साइडबार में Bolna API Key और Agent ID डालें।")
                else:
                    results = []
                    progress_bar = st.progress(0)
                    status_box = st.empty()
                    
                    for index, row in df.iterrows():
                        cust_name = row["Customer_Name"]
                        phone = format_indian_number(row["Phone"])
                        amount = row["EMI_Amount"]
                        due_date = row["Due_Date"]
                        loan_type = row["Loan_Type"]
                        
                        status_box.info(f"📞 कॉल लगाया जा रहा है: **{cust_name}** ({phone}) - ₹{amount}...")
                        
                        if "Demo Mode" in mode:
                            time.sleep(1.5)
                            call_status = "Demo Call Sent"
                            remarks = "Test Successful (No real call)"
                        else:
                            call_status, remarks = trigger_bolna_call(
                                api_key, agent_id, phone, cust_name, amount, due_date, loan_type
                            )
                            time.sleep(call_delay)
                        
                        results.append({
                            "Time": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%I:%M:%S %p"),
                            "Customer_Name": cust_name,
                            "Phone": phone,
                            "EMI_Amount": amount,
                            "Due_Date": due_date,
                            "Status": call_status,
                            "Call_ID / Remarks": remarks
                        })
                        
                        progress_bar.progress((index + 1) / len(df))
                    
                    status_box.success("🎉 सभी कस्टमर्स को कॉलिंग पूरी हो गई है!")
                    
                    # फाइनल रिपोर्ट दिखाना और डाउनलोड बटन
                    result_df = pd.DataFrame(results)
                    st.subheader("📊 कॉलिंग रिपोर्ट")
                    st.dataframe(result_df, use_container_width=True)
                    
                    st.download_button(
                        label="📥 पूरी रिपोर्ट डाउनलोड करें (CSV)",
                        data=result_df.to_csv(index=False).encode("utf-8"),
                        file_name=f"call_report_{datetime.now().strftime('%d_%m_%Y')}.csv",
                        mime="text/csv"
                    )
                    
    except Exception as e:
        st.error(f"फाइल पढ़ने में दिक्कत आई: {e}")
else:
    st.info("👆 शुरू करने के लिए ऊपर से कस्टमर की CSV/Excel फाइल अपलोड करें, या दाईं ओर से सैंपल फाइल डाउनलोड करके टेस्ट करें।")
