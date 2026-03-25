import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import {BrowserRouter as Router, Route, Routes} from "react-router-dom";
import Login from "./Login.jsx";
import Callback from "./Callback.jsx";

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <Router>
      <Routes>
        <Route path="/" element={<Login/>}/>
        <Route path="/callback" element={<Callback/>}/>
        <Route path="/app" element={<App/>}/>
      </Routes>
    </Router>
  </React.StrictMode>,
)