// Two-xApp conflict scenario for the causal-recourse paper.
// Based on NIST's oran-lte-2-lte-distance-handover-lm-processing-delay-example.
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/lte-module.h"
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/oran-module.h"
#include <cstdio>

using namespace ns3;
NS_LOG_COMPONENT_DEFINE("OranTwoXappConflict");

static void
NotifyHoEnb(std::string ctx, uint64_t imsi, uint16_t cellid, uint16_t rnti)
{
    std::cout << Simulator::Now().GetSeconds() << " HO_DONE imsi=" << imsi
              << " cell=" << cellid << " rnti=" << rnti << std::endl;
}

static void
ReverseVelocity(NodeContainer nodes, Time interval)
{
    for (uint32_t i = 0; i < nodes.GetN(); ++i)
    {
        Ptr<ConstantVelocityMobilityModel> m =
            nodes.Get(i)->GetObject<ConstantVelocityMobilityModel>();
        m->SetVelocity(Vector(-m->GetVelocity().x, 0, 0));
    }
    Simulator::Schedule(interval, &ReverseVelocity, nodes, interval);
}

int
main(int argc, char* argv[])
{
    uint16_t numUes = 4;
    uint16_t numEnbs = 3;
    Time simTime = Seconds(120);
    Time lmQueryInterval = Seconds(2);
    Time maxWaitTime = Seconds(0.010);
    std::string procDelay = "ns3::NormalRandomVariable[Mean=0.005|Variance=0.000031]";
    std::string cmmPolicy = "noop"; // "noop" or "single"
    std::string dbFile = "oran-two-xapp.db";
    double enbSpacing = 120.0;
    double ueSpeed = 2.0;
    Time dirFlipInterval = Seconds(20);
    bool dbLog = false;

    CommandLine cmd(__FILE__);
    cmd.AddValue("num-ues", "Number of UEs", numUes);
    cmd.AddValue("sim-time", "Simulated time", simTime);
    cmd.AddValue("lm-query-interval", "RIC LM query period", lmQueryInterval);
    cmd.AddValue("cmm-policy", "CMM policy: noop | single", cmmPolicy);
    cmd.AddValue("db-file", "SQLite DB path", dbFile);
    cmd.AddValue("db-log", "Echo SQL queries", dbLog);
    cmd.AddValue("enb-spacing", "Distance between eNBs", enbSpacing);
    cmd.AddValue("ue-speed", "UE speed m/s", ueSpeed);
    cmd.Parse(argc, argv);

    LogComponentEnable("OranNearRtRic", (LogLevel)(LOG_PREFIX_TIME | LOG_WARN));
    Config::SetDefault("ns3::LteHelper::UseIdealRrc", BooleanValue(false));

    Ptr<LteHelper> lteHelper = CreateObject<LteHelper>();
    Ptr<PointToPointEpcHelper> epcHelper = CreateObject<PointToPointEpcHelper>();
    lteHelper->SetEpcHelper(epcHelper);
    lteHelper->SetSchedulerType("ns3::RrFfMacScheduler");
    lteHelper->SetHandoverAlgorithmType("ns3::NoOpHandoverAlgorithm");

    NodeContainer enbNodes, ueNodes;
    enbNodes.Create(numEnbs);
    ueNodes.Create(numUes);

    Ptr<ListPositionAllocator> pos = CreateObject<ListPositionAllocator>();
    for (uint16_t i = 0; i < numEnbs; ++i)
        pos->Add(Vector(enbSpacing * i, 0, 20));
    for (uint16_t i = 0; i < numUes; ++i)
        pos->Add(Vector(enbSpacing * 0.5 + (i * 15.0), 0, 1.5));

    MobilityHelper mob;
    mob.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mob.SetPositionAllocator(pos);
    mob.Install(enbNodes);
    mob.SetMobilityModel("ns3::ConstantVelocityMobilityModel");
    mob.Install(ueNodes);
    for (uint32_t i = 0; i < ueNodes.GetN(); ++i)
    {
        ueNodes.Get(i)->GetObject<ConstantVelocityMobilityModel>()->SetVelocity(
            Vector(ueSpeed * ((i % 2) ? 1.0 : -1.0), 0, 0));
    }
    Simulator::Schedule(dirFlipInterval, &ReverseVelocity, ueNodes, dirFlipInterval);

    NetDeviceContainer enbLte = lteHelper->InstallEnbDevice(enbNodes);
    NetDeviceContainer ueLte = lteHelper->InstallUeDevice(ueNodes);

    InternetStackHelper inet;
    inet.Install(ueNodes);
    epcHelper->AssignUeIpv4Address(NetDeviceContainer(ueLte));
    for (uint16_t i = 0; i < numUes; ++i)
        lteHelper->Attach(ueLte.Get(i), enbLte.Get(0));
    lteHelper->AddX2Interface(enbNodes);

    // --- ORAN RIC ---
    Ptr<OranHelper> oh = CreateObject<OranHelper>();
    oh->SetAttribute("Verbose", BooleanValue(true));
    oh->SetAttribute("LmQueryInterval", TimeValue(lmQueryInterval));
    oh->SetAttribute("E2NodeInactivityThreshold", TimeValue(Seconds(2)));
    oh->SetAttribute("E2NodeInactivityIntervalRv",
                     StringValue("ns3::ConstantRandomVariable[Constant=2]"));
    oh->SetAttribute("LmQueryMaxWaitTime", TimeValue(maxWaitTime));
    oh->SetAttribute("LmQueryLateCommandPolicy", StringValue("DROP"));

    std::remove(dbFile.c_str());
    oh->SetDataRepository("ns3::OranDataRepositorySqlite",
                          "DatabaseFile", StringValue(dbFile));

    // Two conflicting xApps on the RIC:
    //   default LM -- CCO (distance-based)
    //   second LM  -- ESO proxy (RSRP-based)
    oh->SetDefaultLogicModule("ns3::OranLmLte2LteDistanceHandover",
                              "ProcessingDelayRv", StringValue(procDelay));
    oh->AddLogicModule("ns3::OranLmLte2LteRsrpHandover",
                       "ProcessingDelayRv", StringValue(procDelay));

    // CMM selectable at command line
    if (cmmPolicy == "single")
        oh->SetConflictMitigationModule("ns3::OranCmmSingleCommandPerNode");
    else
        oh->SetConflictMitigationModule("ns3::OranCmmNoop");

    Ptr<OranNearRtRic> ric = oh->CreateNearRtRic();

    // UE terminators
    oh->SetE2NodeTerminator("ns3::OranE2NodeTerminatorLteUe",
                            "RegistrationIntervalRv",
                            StringValue("ns3::ConstantRandomVariable[Constant=1]"),
                            "SendIntervalRv",
                            StringValue("ns3::ConstantRandomVariable[Constant=1]"));
    oh->AddReporter("ns3::OranReporterLocation",
                    "Trigger", StringValue("ns3::OranReportTriggerPeriodic"));
    oh->AddReporter("ns3::OranReporterLteUeCellInfo",
                    "Trigger",
                    StringValue("ns3::OranReportTriggerLteUeHandover[InitialReport=true]"));
    oh->AddReporter("ns3::OranReporterLteUeRsrpRsrq",
                    "Trigger", StringValue("ns3::OranReportTriggerPeriodic"));
    OranE2NodeTerminatorContainer tUes = oh->DeployTerminators(ric, ueNodes);

    // eNB terminators
    oh->SetE2NodeTerminator("ns3::OranE2NodeTerminatorLteEnb",
                            "RegistrationIntervalRv",
                            StringValue("ns3::ConstantRandomVariable[Constant=1]"),
                            "SendIntervalRv",
                            StringValue("ns3::ConstantRandomVariable[Constant=1]"));
    oh->AddReporter("ns3::OranReporterLocation",
                    "Trigger", StringValue("ns3::OranReportTriggerPeriodic"));
    OranE2NodeTerminatorContainer tEnbs = oh->DeployTerminators(ric, enbNodes);

    if (dbLog)
    {
        ric->Data()->TraceConnectWithoutContext(
            "QueryRc",
            MakeCallback(+[](std::string q, std::string a, int rc) {
                std::cout << Simulator::Now().GetSeconds() << " SQL rc=" << rc
                          << " q=\"" << q << "\" args=(" << a << ")" << std::endl;
            }));
    }

    Simulator::Schedule(Seconds(1), &OranHelper::ActivateAndStartNearRtRic, oh, ric);
    Simulator::Schedule(Seconds(1.5), &OranHelper::ActivateE2NodeTerminators, oh, tEnbs);
    Simulator::Schedule(Seconds(2), &OranHelper::ActivateE2NodeTerminators, oh, tUes);

    Config::Connect("/NodeList/*/DeviceList/*/LteEnbRrc/HandoverEndOk",
                    MakeCallback(&NotifyHoEnb));

    Simulator::Stop(simTime);
    Simulator::Run();
    Simulator::Destroy();
    return 0;
}
