/** Red message box for a failed backend request. Renders nothing without a message. */
export default function ErrorAlert({ message }) {
  return message ? <div className="alert alert-danger" role="alert"><span>{message}</span></div> : null;
}
