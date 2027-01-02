import { StyleLanding, generateStyleMetadata } from "../../components/style-landing";

export async function generateMetadata({ searchParams }: { searchParams: Promise<{ arma?: string | string[] }> }) {
  return generateStyleMetadata("gmt", searchParams, "en");
}

export default function Page() {
  return <StyleLanding cls="gmt" lang="en" />;
}
