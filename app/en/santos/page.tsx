import { StyleLanding, generateStyleMetadata } from "../../components/style-landing";

export async function generateMetadata({ searchParams }: { searchParams: Promise<{ arma?: string | string[] }> }) {
  return generateStyleMetadata("santos", searchParams, "en");
}

export default function Page() {
  return <StyleLanding cls="santos" lang="en" />;
}
