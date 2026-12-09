import CommonButton from "@/components/common/widgets/CommonButton";
export default function Home() {
  return (
    <div className="flex min-h-screen flex-col items-centerp-24 bg-[#009191]">
      <div className="flex justify-between gap-2 p-4 w-full bg-[#003636]">

        <div>
        </div>
        <div>
          <CommonButton
            type="button"
            className="bg-[#C2FCFC]"
          >
            Click Me
          </CommonButton>
        </div>
      </div>

      <div className="flex justify-center">
      </div>
    </div>
  );
}
