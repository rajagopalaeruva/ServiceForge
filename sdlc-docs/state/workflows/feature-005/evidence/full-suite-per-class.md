# Full-suite per-class results after T-6..T-18 (T-10)
Command: mvn -B test "-Dtest=!Feature2RestartHttpTest" "-Dserver.port=0" from backend/, exit 0, BUILD SUCCESS. Raw log: full-suite-raw.log (this folder; original %TEMP%\f5-t10.log). Compared per class with baseline-per-class.md, not per test.

[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 3.320 s -- in com.serviceforge.controller.Adr005JacksonPremiseTest
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.020 s -- in com.serviceforge.controller.Adr017JacksonPremiseTest
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.087 s -- in com.serviceforge.controller.ApiExceptionHandlerNotFoundConflictTest
[INFO] Tests run: 14, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.204 s -- in com.serviceforge.controller.BookingOverlapRegressionTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 5.533 s -- in com.serviceforge.controller.Feature2NonFunctionalHttpTest
[INFO] Tests run: 72, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 16.26 s -- in com.serviceforge.controller.Feature2PartsHttpPart1Test
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.460 s -- in com.serviceforge.controller.Feature2RegressionHttpTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.432 s -- in com.serviceforge.controller.Feature3CompatibilityHttpTest
[INFO] Tests run: 22, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 3.310 s -- in com.serviceforge.controller.Feature3StatusChangeStateHttpTest
[INFO] Tests run: 41, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.330 s -- in com.serviceforge.controller.Feature3StatusChangeValidationHttpTest
[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.095 s -- in com.serviceforge.controller.Feature5HttpAccessTest
[INFO] Tests run: 12, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.242 s -- in com.serviceforge.controller.Feature5HttpErrorsSortTest
[INFO] Tests run: 24, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.351 s -- in com.serviceforge.controller.Feature5HttpErrorsTest
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.118 s -- in com.serviceforge.controller.Feature5HttpExistingRoutesTest
[INFO] Tests run: 14, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.127 s -- in com.serviceforge.controller.Feature5HttpListTest
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.333 s -- in com.serviceforge.controller.Feature5HttpSortTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.163 s -- in com.serviceforge.controller.Feature5IsolatedStorePremiseTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.060 s -- in com.serviceforge.controller.Feature5ObservationsTest
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.238 s -- in com.serviceforge.controller.Feature5ParameterBindingPremiseTest
[INFO] Tests run: 11, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.006 s -- in com.serviceforge.controller.JobListParametersUnitTest
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.004 s -- in com.serviceforge.controller.JobStatusControllerTest
[INFO] Tests run: 8, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.036 s -- in com.serviceforge.controller.JobTimeRangeRegressionTest
[INFO] Tests run: 13, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.673 s -- in com.serviceforge.controller.PartsReservationAtomicityHttpTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.139 s -- in com.serviceforge.controller.PatchStatusErrorOrderTest
[INFO] Tests run: 11, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.035 s -- in com.serviceforge.controller.ValidationErrorContractRegressionTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.135 s -- in com.serviceforge.controller.WrongContentTypeIsKnownGapTest
[INFO] Tests run: 28, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.097 s -- in com.serviceforge.dto.ReserveRequestTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.001 s -- in com.serviceforge.model.JobStatusVolatileTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.005 s -- in com.serviceforge.service.JobListServiceNullElementAndStateTest
[INFO] Tests run: 10, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.010 s -- in com.serviceforge.service.JobListServiceNullFieldIsolatedTest
[INFO] Tests run: 16, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.014 s -- in com.serviceforge.service.JobListServiceUnitTest
[INFO] Tests run: 11, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.020 s -- in com.serviceforge.service.PartsReservationServiceStatusChangeTest
[INFO] Tests run: 26, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.042 s -- in com.serviceforge.service.PartsReservationServiceTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.002 s -- in com.serviceforge.service.ReserveReadsStatusUnderLockTest
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.216 s -- in com.serviceforge.service.StatusChangeAndReserveSerialisedTest
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.001 s -- in com.serviceforge.service.TechnicianAvailabilityServiceTest
[INFO] Tests run: 402, Failures: 0, Errors: 0, Skipped: 0
