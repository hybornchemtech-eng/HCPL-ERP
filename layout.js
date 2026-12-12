import "./style.css";
export const metadata = { title: "Hyborn Chemtech ERP", description: "Plant management and EPR ERP" };
export default function RootLayout({children}) {
  return <html lang="en"><body>{children}</body></html>;
}
