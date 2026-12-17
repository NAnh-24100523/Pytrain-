# pragma version 0.4.3
# @title Registry – sổ công chứng mã băm ĐÃ HOÀN CHỈNH (dùng chung cho Lab A11, A12; A9 tự viết bản đầy đủ)
# @license MIT

event Registered:
    doc_hash: indexed(bytes32)
    submitter: indexed(address)
    note: String[64]

struct Record:
    submitter: address
    timestamp: uint256
    note: String[64]

records: public(HashMap[bytes32, Record])


@external
def register(doc_hash: bytes32, note: String[64]):
    assert doc_hash != empty(bytes32), "empty hash"
    assert self.records[doc_hash].submitter == empty(address), "already registered"
    self.records[doc_hash] = Record(submitter=msg.sender, timestamp=block.timestamp, note=note)
    log Registered(doc_hash=doc_hash, submitter=msg.sender, note=note)


@view
@external
def verify(doc_hash: bytes32) -> (bool, address, uint256):
    r: Record = self.records[doc_hash]
    return (r.submitter != empty(address), r.submitter, r.timestamp)
