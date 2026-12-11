import { MeetingDetailLoader } from "@/components/meeting-detail-loader";

export default async function MeetingPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <MeetingDetailLoader id={id} />;
}
