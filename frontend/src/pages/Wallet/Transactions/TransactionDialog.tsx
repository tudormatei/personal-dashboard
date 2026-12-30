import Button from "../../../components/Button/Button";
import Dialog from "../../../components/Dialog/Dialog";
import { Actions } from "../../../components/Layout/Layout";
import { DetailList } from "../../../components/PhoneList/PhoneList.styled";
import { getDetails, getName, type Transaction } from "./transaction";

type TransactionDialogProps = {
  transaction: Transaction;
  onClose: () => void;
};

const TransactionDialog = ({ transaction, onClose }: TransactionDialogProps) => (
  <Dialog title={getName(transaction)} onClose={onClose}>
    <DetailList>
      {getDetails(transaction).map(([label, detail]) => [
        <dt key={`${label}-label`}>{label}</dt>,
        <dd key={label}>{detail}</dd>,
      ])}
    </DetailList>
    <Actions>
      <Button variant="quiet" onClick={onClose}>
        Close
      </Button>
    </Actions>
  </Dialog>
);

export default TransactionDialog;
