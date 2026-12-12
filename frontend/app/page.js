"use client";
import {useEffect, useState} from "react";
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const modules = [
 ["store","Store","Receipts, GRN, weighing and stock records"],
 ["production","Production","Shift feed, process conditions, output and residues"],
 ["lab_qc","Lab & QC","Supplier COA, Hyborn tests, sampling and approvals"],
 ["epr","EPR Compliance","Source evidence, eligible inputs, output links and dispatch"]
];
const fields = {
 store:[
  ["receipt_date","Receipt date","date"],["supplier","Supplier","text"],["invoice_number","Supplier invoice number","text"],
  ["challan_number","Delivery challan number","text"],["material","Material received","text"],["source_category","Source category","select:Battery-derived;Commercial purchased solution;Other"],
  ["gross_weight_kg","Gross weight (kg)","number"],["tare_weight_kg","Tare weight (kg)","number"],["net_weight_kg","Net weight (kg)","number"],
  ["vehicle_number","Vehicle number","text"],["warehouse","Storage location","text"],["grn_number","GRN number","text"],["document_reference","Document reference","text"],["remarks","Remarks","textarea"]
 ],
 production:[
  ["production_date","Production date","date"],["shift","Shift","select:Day;Night;General"],["line_or_circuit","Line / circuit","text"],
  ["feed_material","Feed material","text"],["feed_quantity_kg","Feed quantity (kg)","number"],["batch_ids","Input batch IDs (comma-separated)","text"],
  ["process_temperature_c","Process temperature (°C)","number"],["process_ph","Process pH","number"],["process_duration_hours","Process duration (hours)","number"],
  ["chemical_name","Chemical name","text"],["chemical_quantity_kg","Chemical consumption (kg)","number"],["output_product","Output product","text"],
  ["output_quantity_kg","Output quantity (kg)","number"],["residue_type","Residue type","text"],["residue_quantity_kg","Residue quantity (kg)","number"],
  ["wastewater_quantity_l","Wastewater quantity (L)","number"],["dispatch_reference","Dispatch reference","text"],["remarks","Remarks","textarea"]
 ],
 lab_qc:[
  ["sample_id","Sample ID","text"],["sample_date","Sample date","date"],["sample_type","Sample type","select:Incoming material;In-process;Finished product;Residue;Wastewater"],
  ["batch_id","Batch ID","text"],["analysis_basis","Analysis basis","select:Dry basis;Wet basis;As received"],["unit","Result unit","select:wt%;g/L;ppm;mg/L"],
  ["test_method","Test method","text"],["instrument","Instrument","text"],["supplier_declared_coa","Supplier-declared COA (reference / values)","textarea"],
  ["hyborn_actual_result","Hyborn actual test result (reference / values)","textarea"],
  ["moisture_pct","Moisture (%)","number"],["ni_pct","Ni (%)","number"],["co_pct","Co (%)","number"],["mn_pct","Mn (%)","number"],
  ["li_pct","Li (%)","number"],["cu_pct","Cu (%)","number"],["fe_pct","Fe (%)","number"],["al_pct","Al (%)","number"],
  ["ca_pct","Ca (%)","number"],["mg_pct","Mg (%)","number"],["zn_pct","Zn (%)","number"],["cd_pct","Cd (%)","number"],
  ["approval_status","QC approval status","select:Pending;Approved;Rejected"],["approved_by","Approved by","text"],["remarks","Remarks","textarea"]
 ],
 epr:[
  ["source_category","Source category","select:Battery waste;Battery black mass;Commercial nickel solution;Other"],
  ["source_entity","Source entity / supplier","text"],["recycler_registration_ref","Recycler registration reference","text"],
  ["source_evidence_ref","Source evidence document reference","text"],["input_batch_id","Input batch ID","text"],["input_quantity_kg","Input quantity (kg)","number"],
  ["eligible_quantity_kg","EPR-eligible quantity (kg)","number"],["linked_output_batch_ids","Linked output batch IDs","text"],["product_type","Recovered product","text"],
  ["recovered_quantity_kg","Recovered quantity (kg)","number"],["residue_reference","Residue record reference","text"],["dispatch_reference","Dispatch reference","text"],
  ["buyer","Buyer / recipient","text"],["dispatch_date","Dispatch date","date"],["epr_review_status","EPR review status","select:Pending;Verified;Rejected"],["review_notes","Review notes","textarea"]
 ]
};
export default function Home(){
 const [token,setToken]=useState(""); const [username,setUsername]=useState("admin"); const [password,setPassword]=useState("");
 const [dept,setDept]=useState(""); const [dashboard,setDashboard]=useState(null); const [module,setModule]=useState("store");
 const [rows,setRows]=useState([]); const [title,setTitle]=useState(""); const [batch,setBatch]=useState("");
 const [values,setValues]=useState({}); const [message,setMessage]=useState(""); const [attachments,setAttachments]=useState([]);
 async function request(path,options={}){
  const res=await fetch(API+path,{...options,headers:{"Content-Type":"application/json",...(token?{Authorization:`Bearer ${token}`}:{})}});
  const data=await res.json(); if(!res.ok)throw new Error(data.detail||"Request failed"); return data;
 }
 async function refresh(){setDashboard(await request("/dashboard"));setRows(await request("/records/"+module));}
 async function login(e){
  e.preventDefault();setMessage("");
  try{const form=new URLSearchParams({username,password});const res=await fetch(API+"/auth/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:form});
   const d=await res.json();if(!res.ok)throw new Error(d.detail||"Login failed");setToken(d.access_token);setDept(d.department);setMessage("Signed in successfully");
  }catch(e){setMessage(e.message);}
 }
 useEffect(()=>{if(token)request("/dashboard").then(setDashboard).catch(e=>setMessage(e.message));},[token]);
 useEffect(()=>{if(token)request("/records/"+module).then(setRows).catch(e=>setMessage(e.message));setValues({});},[token,module]);
 async function save(e){
  e.preventDefault();
  const data={}; for(const [k,v] of Object.entries(values)) if(v!=="") data[k]=["gross_weight_kg","tare_weight_kg","net_weight_kg","feed_quantity_kg","process_temperature_c","process_ph","process_duration_hours","chemical_quantity_kg","output_quantity_kg","residue_quantity_kg","wastewater_quantity_l","moisture_pct","ni_pct","co_pct","mn_pct","li_pct","cu_pct","fe_pct","al_pct","ca_pct","mg_pct","zn_pct","cd_pct","input_quantity_kg","eligible_quantity_kg","recovered_quantity_kg"].includes(k)?Number(v):v;
  try{
   const created=await request("/records/"+module,{method:"POST",body:JSON.stringify({title,batch_id:batch||null,data,status:"draft"})});
   if(attachments.length){
    const fd=new FormData(); fd.append("module",module); fd.append("record_id",created.id);
    if(batch) fd.append("batch_id",batch); attachments.forEach(file=>fd.append("files",file));
    const uploadRes=await fetch(API+"/documents/upload",{method:"POST",headers:{Authorization:`Bearer ${token}`},body:fd});
    const uploadData=await uploadRes.json(); if(!uploadRes.ok) throw new Error(uploadData.detail||"File upload failed");
   }
   setTitle("");setBatch("");setValues({});setAttachments([]);setMessage("Record and attached files saved. Verify the record and documents before approval.");await refresh();
  }catch(e){setMessage(e.message);}
 }
 async function review(id,decision){
  try{await request(`/records/${module}/${id}/review?decision=${decision}`,{method:"POST"});setMessage(`Record ${decision}`);await refresh();}
  catch(e){setMessage(e.message);}
 }
 if(!token)return <main className="login"><section className="panel"><div className="brand">HYBORN <span>CHEMTECH</span></div><h1>Plant Management ERP</h1><p>Secure department workspace</p><form onSubmit={login}><label>Username<input value={username} onChange={e=>setUsername(e.target.value)} required/></label><label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label><button>Sign in</button></form>{message&&<p className="message">{message}</p>}<small>Use the administrator credentials configured by your deployment team.</small></section></main>;
 return <main className="shell"><header><div><div className="brand">HYBORN <span>CHEMTECH</span></div><small>Plant Management & EPR ERP</small></div><div className="user">{dept.replace("_"," & ")} · <button className="secondary" onClick={()=>{setToken("");setDashboard(null)}}>Sign out</button></div></header>
 <section className="welcome"><div><p className="eyebrow">CENTRAL MANAGEMENT WORKSPACE</p><h1>Plant overview</h1><p>Connected operations, quality and compliance records.</p></div><div className="metric"><b>{dashboard?.total_records??"—"}</b><span>Total records</span></div></section>
 <section className="cards">{modules.map(([id,name,desc])=><button key={id} className={`module ${module===id?"selected":""}`} onClick={()=>setModule(id)}><b>{name}</b><span>{desc}</span><strong>{dashboard?.record_counts?.[id]??0} records</strong></button>)}</section>
 <section className="content"><div className="sectionhead"><div><p className="eyebrow">DEPARTMENT WORKSPACE</p><h2>{modules.find(x=>x[0]===module)[1]} entry</h2></div><span className="pill">New draft</span></div>
 <form className="entry" onSubmit={save}><div className="formgrid"><label>Record title<input value={title} onChange={e=>setTitle(e.target.value)} placeholder="e.g. Raw material receipt / Night shift report" required/></label><label>Batch ID<input value={batch} onChange={e=>setBatch(e.target.value)} placeholder="e.g. HCPL-2026-0001"/></label>
 {fields[module].map(([key,label,type])=><label key={key}>{label}{type==="textarea"?<textarea rows="2" value={values[key]||""} onChange={e=>setValues({...values,[key]:e.target.value})}/>:type.startsWith("select:")?<select value={values[key]||""} onChange={e=>setValues({...values,[key]:e.target.value})}><option value="">Select...</option>{type.slice(7).split(";").map(v=><option key={v}>{v}</option>)}</select>:<input type={type} step={type==="number"?"any":undefined} value={values[key]||""} onChange={e=>setValues({...values,[key]:e.target.value})}/>}</label>)}</div><label className="photo-upload">Attach photos and PDF documents
 <input type="file" accept="image/jpeg,image/png,image/webp,application/pdf,.pdf" capture="environment" multiple onChange={e=>setAttachments(Array.from(e.target.files||[]))}/>
 <small>JPG, PNG or WEBP: up to 10 MB each · PDF: up to 20 MB each · maximum 10 files per upload</small>
 {attachments.length>0&&<small>{attachments.length} file(s) selected: {attachments.map(f=>f.name).join(", ")}</small>}
 </label><button>Save draft</button></form>
 {message&&<p className="message">{message}</p>}<h3>Recent records</h3>{rows.length===0?<p className="muted">No records in this module yet.</p>:<div className="table">{rows.map(r=><div className="record" key={r.id}><div><b>{r.title}</b><small>{r.batch_id||"No batch ID"} · {new Date(r.created_at).toLocaleString()}</small></div><span>{r.status}</span>{(dept==="management"||(module==="lab_qc"&&dept==="lab_qc"))&&r.status==="draft"&&<div className="actions"><button onClick={()=>review(r.id,"approved")}>Approve</button><button className="reject" onClick={()=>review(r.id,"rejected")}>Reject</button></div>}</div>)}</div>}
 </section><footer>Hyborn Chemtech · Draft data is not a verified stock, metal balance or statutory EPR claim.</footer></main>;
}
