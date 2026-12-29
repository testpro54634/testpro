import{notFound}from"next/navigation";import{AdminWorkspace}from"../../../components/admin-workspace";
const allowed=["tests","questions","students","payments","reports"] as const;
export function generateStaticParams(){return allowed.map(section=>({section}))}
export default async function Page({params}:{params:Promise<{section:string}>}){const{section}=await params;if(!allowed.includes(section as typeof allowed[number]))notFound();return <AdminWorkspace section={section as typeof allowed[number]}/>}
