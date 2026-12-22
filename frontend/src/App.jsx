import React from 'react';
import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';

const API = `${import.meta.env.VITE_API_URL}/api`;
const emptyDevice = { device_id:'', name:'', location:'' };
const emptyRule = { name:'', event_type:'temperature', field:'temperature', operator:'gt', threshold:50, enabled:true };

export default function App() {
  const [tab, setTab] = useState('Overview');
  const [stats, setStats] = useState({});
  const [devices, setDevices] = useState([]);
  const [events, setEvents] = useState([]);
  const [rules, setRules] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [deviceForm, setDeviceForm] = useState(emptyDevice);
  const [ruleForm, setRuleForm] = useState(emptyRule);
  const [showDevice, setShowDevice] = useState(false);
  const [showRule, setShowRule] = useState(false);
  const [error, setError] = useState('');
  const [connection, setConnection] = useState('Connecting');

  const load = useCallback(async () => {
    try {
      const [s,d,e,r,i] = await Promise.all([
        axios.get(`${API}/stats/`), axios.get(`${API}/devices/`), axios.get(`${API}/events/`),
        axios.get(`${API}/rules/`), axios.get(`${API}/incidents/`)
      ]);
      setStats(s.data); setDevices(d.data); setEvents(e.data); setRules(r.data); setIncidents(i.data); setError('');
    } catch { setError('Cannot reach backend. Start Django at http://127.0.0.1:8000.'); }
  }, []);

  useEffect(() => { load(); const timer = setInterval(load, 5000); return () => clearInterval(timer); }, [load]);
  useEffect(() => {
    let socket;
    let retry;
    let stopped = false;
    const connect = () => {
      socket = new WebSocket(
  `${import.meta.env.VITE_WS_URL}/ws/operations/`
);
      socket.onopen = () => setConnection('Live');
      socket.onmessage = () => load();
      socket.onclose = () => { setConnection('Reconnecting'); if (!stopped) retry = setTimeout(connect, 2500); };
      socket.onerror = () => socket.close();
    };
    connect();
    return () => { stopped = true; clearTimeout(retry); socket?.close(); };
  }, [load]);

  const addDevice = async (e) => {
    e.preventDefault();
    try { await axios.post(`${API}/devices/`, deviceForm); setDeviceForm(emptyDevice); setShowDevice(false); load(); }
    catch (err) { setError(JSON.stringify(err.response?.data || 'Could not create device')); }
  };
  const addRule = async (e) => {
    e.preventDefault();
    try { await axios.post(`${API}/rules/`, {...ruleForm, threshold:Number(ruleForm.threshold)}); setRuleForm(emptyRule); setShowRule(false); load(); }
    catch (err) { setError(JSON.stringify(err.response?.data || 'Could not create rule')); }
  };
  const incidentAction = async (id, action) => { try { await axios.post(`${API}/incidents/${id}/${action}/`); load(); } catch (err) { setError(JSON.stringify(err.response?.data || 'Action failed')); } };
  const runOfflineCheck = async () => { try { await axios.post(`${API}/devices/check-offline/`, {timeout_seconds:30}); load(); } catch { setError('Offline check failed'); } };

  const nav = ['Overview','Devices','Events','Rules','Incidents'];
  return <div className="app-shell">
    <aside className="sidebar"><div className="brand"><span className="brand-mark">O</span><div><b>OpsControl</b><small>REAL-TIME OPERATIONS</small></div></div>
      <div className="nav-label">WORKSPACE</div>{nav.map(item => <button key={item} className={`nav-item ${tab===item?'active':''}`} onClick={()=>setTab(item)}><span>{({Overview:'▦',Devices:'▣',Events:'≋',Rules:'◇',Incidents:'⚑'})[item]}</span>{item}</button>)}
      <div className="sidebar-bottom"><span className={`dot ${connection==='Live'?'green':'yellow'}`}></span><div><b>{connection}</b><small>Backend connection</small></div></div>
    </aside>
    <main className="main"><header className="topbar"><div><div className="eyebrow">OPERATIONS / {tab.toUpperCase()}</div><h1>{tab}</h1></div><div className="top-actions"><span className={`connection ${connection==='Live'?'connected':''}`}>● {connection}</span><button className="btn secondary" onClick={load}>↻ Refresh</button></div></header>
      {error && <div className="error-banner">{error}<button onClick={()=>setError('')}>×</button></div>}
      {tab==='Overview' && <><section className="stats-grid"><Stat label="Total devices" value={stats.total_devices??0} icon="▣"/><Stat label="Online devices" value={stats.online_devices??0} icon="⌁" tone="green"/><Stat label="Offline devices" value={stats.offline_devices??0} icon="⌁" tone="red"/><Stat label="Open incidents" value={stats.open_incidents??0} icon="⚑" tone="orange"/><Stat label="Events received" value={stats.total_events??0} icon="≋"/></section>
        <div className="content-grid"><section className="panel"><PanelHead title="Device status" action={<button className="text-btn" onClick={()=>setTab('Devices')}>View all →</button>}/><DeviceTable devices={devices.slice(0,6)}/></section><section className="panel"><PanelHead title="Active incidents" action={<button className="text-btn" onClick={()=>setTab('Incidents')}>View all →</button>}/><IncidentList incidents={incidents.filter(x=>x.status!=='resolved').slice(0,5)} onAction={incidentAction}/></section></div>
        <section className="panel"><PanelHead title="Latest events" action={<button className="text-btn" onClick={()=>setTab('Events')}>View all →</button>}/><EventTable events={events.slice(0,6)}/></section></>}
      {tab==='Devices' && <section className="panel"><PanelHead title="Registered devices" action={<><button className="btn secondary" onClick={runOfflineCheck}>Check offline devices</button><button className="btn primary" onClick={()=>setShowDevice(!showDevice)}>+ Add device</button></>}/>{showDevice&&<form className="inline-form" onSubmit={addDevice}><input placeholder="Device ID (DEV001)" value={deviceForm.device_id} onChange={e=>setDeviceForm({...deviceForm,device_id:e.target.value})} required/><input placeholder="Device name" value={deviceForm.name} onChange={e=>setDeviceForm({...deviceForm,name:e.target.value})} required/><input placeholder="Location" value={deviceForm.location} onChange={e=>setDeviceForm({...deviceForm,location:e.target.value})}/><button className="btn primary">Save device</button></form>}<DeviceTable devices={devices}/></section>}
      {tab==='Events' && <section className="panel"><PanelHead title="Incoming events" action={<span className="muted">Latest 200 events</span>}/><EventTable events={events}/></section>}
      {tab==='Rules' && <section className="panel"><PanelHead title="Detection rules" action={<button className="btn primary" onClick={()=>setShowRule(!showRule)}>+ Create rule</button>}/>{showRule&&<form className="inline-form rule-form" onSubmit={addRule}><input placeholder="Rule name" value={ruleForm.name} onChange={e=>setRuleForm({...ruleForm,name:e.target.value})} required/><input placeholder="Event type" value={ruleForm.event_type} onChange={e=>setRuleForm({...ruleForm,event_type:e.target.value})} required/><input placeholder="Payload field" value={ruleForm.field} onChange={e=>setRuleForm({...ruleForm,field:e.target.value})} required/><select value={ruleForm.operator} onChange={e=>setRuleForm({...ruleForm,operator:e.target.value})}><option value="gt">Greater than</option><option value="gte">Greater or equal</option><option value="lt">Less than</option><option value="eq">Equal</option></select><input type="number" value={ruleForm.threshold} onChange={e=>setRuleForm({...ruleForm,threshold:e.target.value})}/><button className="btn primary">Save rule</button></form>}<div className="table-wrap"><table><thead><tr><th>RULE NAME</th><th>EVENT TYPE</th><th>CONDITION</th><th>THRESHOLD</th><th>STATUS</th></tr></thead><tbody>{rules.map(r=><tr key={r.id}><td><b>{r.name}</b></td><td>{r.event_type}</td><td>{r.field} {r.operator}</td><td>{r.threshold}</td><td><Status value={r.enabled?'Enabled':'Disabled'}/></td></tr>)}</tbody></table>{!rules.length&&<Empty text="No rules yet. Create a rule to detect abnormal events."/>}</div></section>}
      {tab==='Incidents' && <section className="panel"><PanelHead title="Incident management" action={<span className="muted">{incidents.length} total</span>}/><IncidentList incidents={incidents} onAction={incidentAction} showAll/></section>}
      <footer>OpsControl · Appscrip FDE prototype <span>Data refreshes automatically · WebSocket: {connection}</span></footer>
    </main>
  </div>;
}
function Stat({label,value,icon,tone=''}) { return <div className="stat-card"><div className={`stat-icon ${tone}`}>{icon}</div><div><div className="stat-value">{value}</div><div className="stat-label">{label}</div></div></div>; }
function PanelHead({title,action}) { return <div className="panel-head"><h2>{title}</h2><div className="panel-actions">{action}</div></div>; }
function Status({value}) { const cls=value==='online'?'green':value==='offline'?'red':value==='Open'||value==='open'?'red':value==='Acknowledged'||value==='acknowledged'?'orange':value==='Resolved'||value==='resolved'?'green':'gray'; return <span className={`status ${cls}`}>{value}</span>; }
function Empty({text}) { return <div className="empty">{text}</div>; }
function DeviceTable({devices}) { return <div className="table-wrap"><table><thead><tr><th>DEVICE</th><th>LOCATION</th><th>STATUS</th><th>LAST SEEN</th></tr></thead><tbody>{devices.map(d=><tr key={d.id}><td><b>{d.name}</b><small className="sub-cell">{d.device_id}</small></td><td>{d.location||'—'}</td><td><Status value={d.status}/></td><td>{d.last_seen?new Date(d.last_seen).toLocaleString():'Never'}</td></tr>)}</tbody></table>{!devices.length&&<Empty text="No devices registered. Add a device or start the simulator."/>}</div>; }
function EventTable({events}) { return <div className="table-wrap"><table><thead><tr><th>EVENT ID</th><th>DEVICE</th><th>TYPE</th><th>PAYLOAD</th><th>DEVICE TIME</th><th>RECEIVED</th></tr></thead><tbody>{events.map(e=><tr key={e.id}><td><b>{e.event_id}</b></td><td>{e.device_id}</td><td>{e.event_type}</td><td><code>{JSON.stringify(e.payload)}</code></td><td>{new Date(e.device_timestamp).toLocaleTimeString()}</td><td>{new Date(e.received_at).toLocaleTimeString()}</td></tr>)}</tbody></table>{!events.length&&<Empty text="No events received yet. Start the device simulator."/>}</div>; }
function IncidentList({incidents,onAction,showAll=false}) { return <div className="incident-list">{incidents.map(i=><div className="incident-row" key={i.id}><div className="incident-symbol">⚑</div><div className="incident-info"><b>{i.title}</b><p>{i.device_id} · {i.description}</p><small>{new Date(i.created_at).toLocaleString()}</small></div><div className="incident-controls"><Status value={i.status}/>{i.status==='open'&&<button className="small-btn" onClick={()=>onAction(i.id,'acknowledge')}>Acknowledge</button>}{i.status!=='resolved'&&<button className="small-btn resolve" onClick={()=>onAction(i.id,'resolve')}>Resolve</button>}</div></div>)}{!incidents.length&&<Empty text="No incidents. All monitored rules are currently clear."/>}</div>; }
