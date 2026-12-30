"use client";
import {useEffect,useState} from "react";
import {Shell} from "../../components/shell";
import {ResultReview} from "../../components/result-review";
export default function Page(){const[id,setId]=useState("");useEffect(()=>{setId(new URLSearchParams(window.location.search).get("attempt_id")||"");},[]);return <Shell>{id?<ResultReview attemptId={id}/>:<section className="dashboard-wrap container"><h1>Test <span>result</span></h1><p>Open the result link from your student dashboard.</p></section>}</Shell>;}