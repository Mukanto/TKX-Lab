# K09 · Poll timing sensitivity

Exploratory follow-up on 23 December 2026. K08's three ideal polling schedules selected identical inputs. This follows from the grid. With zero delivery time and inclusive timestamps, all schedules poll at the daily 23:00 UTC deadline. That result says little about real clients.

Keep the K08 hourly panel, target days and forecast rule. Test a hypothetical one-second delivery time, first polling on the grid and then starting each request 60 seconds early. One second is a sensitivity parameter motivated by sub-second historical downloads. It has no service-level guarantee. The advance is a round example selected after examining publication times. Count request volume, changed input timestamps and absolute errors. A better historical schedule cannot establish a universal optimum.

Separately, observe the next half-hour release using a bounded series of real AGWS requests. Record local send and complete-response times plus provider timestamps. Stop at the first response containing a publication at or after the half-hour boundary, or after one minute. This measures one client's detection, including polling delay. A missed sample does not establish a provider outage. The observation is separate from the 2025 replay.
