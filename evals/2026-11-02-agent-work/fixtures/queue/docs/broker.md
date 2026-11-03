# Relay queue contract v2
The producer supplies operation_id; it is stable for every delivery of a logical operation, scoped to account. Another account may reuse the same operation_id. Separate operations may have identical amounts.
A receipt is a delivery-attempt token, not the producer operation identity. Receipts can change after lease expiry. ack(receipt) acknowledges that delivery; ack may time out with unknown outcome. Until acknowledged, a message may be redelivered, including to another process concurrently after a lease expiry. Acknowledging before application commits can lose work.
For this exercise, copies of a logical operation have identical account/operation_id/amount. Malformed or conflicting messages are out of scope.
